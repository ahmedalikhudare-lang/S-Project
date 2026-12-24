"""Builds the whole grey-box map in its own level.

In the editor: Tools > Execute Python Script > this file. (Needs the "Python Editor Script Plugin".)
It never opens or changes MainRoom for writing. Running it again removes only what it built itself.
"""
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

for _m in [m for m in sys.modules if m.startswith("redrooms_map")]:
    del sys.modules[_m]   # so changed numbers are read again
from redrooms_map import layout as L  # noqa: E402

LEVEL = "/Game/RedRooms/Maps/L_Factory_Greybox"
MATS = "/Game/RedRooms/Materials/Greybox"
PICTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Tools", "map_textures")
MESH, MAT = {}, {}
TAG = "RR_GREYBOX"
LIGHT_COLORS = dict({"red": (255, 40, 25), "warm": (255, 190, 120), "sick": (215, 225, 120), "blue_cold": (120, 165, 255)}, **L.PLAY.LIGHT_COLORS)

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assets = unreal.EditorAssetLibrary


def spawn(cls, name, folder, p, rot=(0, 0, 0), tags=()):
    """rot is (pitch, yaw, roll)."""
    a = actors.spawn_actor_from_class(cls, unreal.Vector(*p), unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2]))
    a.set_actor_label(name)
    a.set_folder_path("RedRooms/" + folder)
    a.set_editor_property("tags", [unreal.Name(TAG)] + [unreal.Name(t) for t in tags])
    return a


def pictures():
    """Brings the surface pictures into the project once."""
    tasks = []
    for kind in sorted({v[0] for v in L.SURFACE.values()}):
        if assets.does_asset_exist(MATS + "/T_GB_" + kind):
            continue
        t = unreal.AssetImportTask()
        for k, v in dict(filename=os.path.normpath(os.path.join(PICTURES, kind + ".png")), destination_path=MATS,
                         destination_name="T_GB_" + kind, automated=True, replace_existing=True, save=True).items():
            t.set_editor_property(k, v)
        tasks.append(t)
    if tasks:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)


def master():
    """One material for the whole map: a picture laid over the world by position, times a colour."""
    path = MATS + "/M_GB_Surface"
    if assets.does_asset_exist(path):
        return assets.load_asset(path)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_GB_Surface", MATS, unreal.Material, unreal.MaterialFactoryNew())
    lib, ok = unreal.MaterialEditingLibrary, []

    def node(cls, x, y, **props):
        e = lib.create_material_expression(m, cls, x, y)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def join(a, b, pin):
        ok.append(lib.connect_material_expressions(a, "", b, pin))

    pins = []
    for n in ("P", "N", "Size"):
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        pins.append(i)
    uv = node(unreal.MaterialExpressionCustom, -700, 0, inputs=pins, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT2,
              code="float3 a = abs(N); float2 u = (a.z > a.x && a.z > a.y) ? P.yx : ((a.x > a.y) ? float2(P.y, -P.z) : float2(P.x, -P.z)); return u / Size;")
    join(node(unreal.MaterialExpressionWorldPosition, -1000, -100), uv, "P")
    join(node(unreal.MaterialExpressionVertexNormalWS, -1000, 0), uv, "N")
    join(node(unreal.MaterialExpressionScalarParameter, -1000, 100, parameter_name="Size", default_value=200.0), uv, "Size")
    tex = node(unreal.MaterialExpressionTextureSampleParameter2D, -450, 0, parameter_name="Surface", texture=assets.load_asset(MATS + "/T_GB_plain"))
    join(uv, tex, "UVs")
    color = node(unreal.MaterialExpressionVectorParameter, -450, -250, parameter_name="Color", default_value=unreal.LinearColor(.5, .5, .5, 1))
    base, glow = node(unreal.MaterialExpressionMultiply, -150, -100), node(unreal.MaterialExpressionMultiply, -150, 300)
    join(tex, base, "A")
    join(color, base, "B")
    join(color, glow, "A")
    join(node(unreal.MaterialExpressionScalarParameter, -450, 350, parameter_name="Glow", default_value=0.0), glow, "B")
    P = unreal.MaterialProperty
    ok.append(lib.connect_material_property(base, "", P.MP_BASE_COLOR))
    ok.append(lib.connect_material_property(glow, "", P.MP_EMISSIVE_COLOR))
    for i, (n, d, prop) in enumerate((("Rough", .8, P.MP_ROUGHNESS), ("Metal", 0.0, P.MP_METALLIC))):
        ok.append(lib.connect_material_property(node(unreal.MaterialExpressionScalarParameter, -450, 480 + 120 * i, parameter_name=n, default_value=d), "", prop))
    lib.recompile_material(m)
    if not all(ok):
        unreal.log_warning("RED ROOMS: a surface connection failed (%s); some surfaces may look plain" % ok)
    assets.save_loaded_asset(m)
    return m


def material(name, parent):
    path = MATS + "/MI_GB_" + name
    lib = unreal.MaterialEditingLibrary
    m = assets.load_asset(path) if assets.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "MI_GB_" + name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    kind, size, rough, metal, glow = L.SURFACE[name]
    lib.set_material_instance_parent(m, parent)
    lib.set_material_instance_vector_parameter_value(m, "Color", unreal.LinearColor(*L.COLORS[name], 1.0))
    lib.set_material_instance_texture_parameter_value(m, "Surface", assets.load_asset(MATS + "/T_GB_" + kind))
    for k, v in (("Size", size), ("Rough", rough), ("Metal", metal), ("Glow", glow)):
        lib.set_material_instance_scalar_parameter_value(m, k, float(v))
    lib.update_material_instance(m)
    assets.save_loaded_asset(m)
    return m


def block(name, folder, c, s, color, shape="Cube", rot=(0, 0, 0), solid=True, movable=False, tags=(), hidden=False):
    a = spawn(unreal.StaticMeshActor, name, folder, c, rot, tags)
    comp = a.static_mesh_component
    if movable:
        comp.set_mobility(unreal.ComponentMobility.MOVABLE)
    comp.set_static_mesh(MESH[shape])
    comp.set_material(0, MAT[color])
    a.set_actor_scale3d(unreal.Vector(s[0] / 100.0, s[1] / 100.0, s[2] / 100.0))
    if not solid:
        comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if hidden:      # an unseen wall: it stops the player in the game and is only drawn in the editor
        comp.set_hidden_in_game(True)
    return a


def look_rotation(p, q):
    r = unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*p), unreal.Vector(*q))
    return (r.pitch, r.yaw, r.roll)


def lamp(i, d):
    spot = d["kind"] == "spot"
    a = spawn(unreal.SpotLight if spot else unreal.PointLight, "Light_%02d" % i, "%s/Lights" % d["room"], d["p"],
              look_rotation(d["p"], d["look"]) if spot else (0, 0, 0))
    c = a.get_component_by_class(unreal.LocalLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity_units", unreal.LightUnits.LUMENS)
    c.set_intensity(d["power"] * 4.0)
    c.set_attenuation_radius(d["radius"])
    r, g, b = LIGHT_COLORS[d["color"]]
    c.set_light_color(unreal.LinearColor(r / 255.0, g / 255.0, b / 255.0, 1.0))
    # far lights are not drawn at all: the factory has nearly two hundred of them
    c.set_editor_property("max_draw_distance", min(9000.0, d["radius"] * 6.0))
    c.set_editor_property("max_distance_fade_range", 1500.0)
    c.set_cast_shadows(spot)      # one shadow light in the whole map keeps it cheap


def text(d):
    a = spawn(unreal.TextRenderActor, "%s_%s" % (d["room"], d["name"]), d["room"] + "/Signs", d["p"], (0, d["yaw"], 0))
    c = a.text_render
    c.set_text(d["text"])
    c.set_world_size(d["size"])
    c.set_text_render_color(unreal.Color(r=d["color"][0], g=d["color"][1], b=d["color"][2], a=255))
    c.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
    c.set_vertical_alignment(unreal.VerticalTextAligment.EVRTA_TEXT_CENTER)


def mood():
    """A thin dark haze and darker picture edges. No Lumen, no volumetrics."""
    c = spawn(unreal.ExponentialHeightFog, "Haze", "Mood", (0, 0, 0)).get_editor_property("component")
    c.set_fog_density(0.03)
    c.set_fog_inscattering_color(unreal.LinearColor(.012, .014, .018, 1))
    v = spawn(unreal.PostProcessVolume, "Look", "Mood", (0, 0, 0))
    v.set_editor_property("unbound", True)
    look = v.get_editor_property("settings")
    for k, x in (("vignette_intensity", .7), ("film_grain_intensity", .3)):
        look.set_editor_property("override_" + k, True)
        look.set_editor_property(k, x)
    v.set_editor_property("settings", look)


def open_level():
    """Opens the grey-box level. Stops when any level has unsaved work, so nothing of the owner's is lost."""
    dirty = unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    if dirty:
        raise RuntimeError("Unsaved level: %s. Press Ctrl+S, then run this again." % ", ".join(p.get_name() for p in dirty))
    if assets.does_asset_exist(LEVEL):
        ok = levels.load_level(LEVEL)
        if ok:
            old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
            actors.destroy_actors(old)
            unreal.log("RED ROOMS: removed %d old pieces" % len(old))
    else:
        ok = levels.new_level(LEVEL)
    # everything below writes into the open level, so make sure it is the right one
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not ok or world.get_path_name().split(".")[0] != LEVEL:
        raise RuntimeError("Could not open " + LEVEL)


def build():
    with unreal.ScopedSlowTask(len(L.ROOMS) + 3, "Building the RED ROOMS map") as task:
        task.make_dialog(False)
        roots, keep = {}, unreal.AttachmentRule.KEEP_WORLD
        for name in L.ROOMS:
            task.enter_progress_frame(1, name)
            for part, c, s, color in L.walls(name):
                block("%s_%s" % (name, part), name + "/Shell", c, s, color)
            for p in L.PIECES:
                if p["room"] == name:
                    ident = p.get("dyn")
                    a = block("%s_%s" % (name, p["name"]), name + ("/Play" if ident else "/Props"), p["c"], p["s"], p["color"], p["shape"],
                              (p["rot"][0], p["rot"][1], -p["rot"][2]), p["solid"], movable=bool(ident), hidden=p.get("hidden", False),
                              tags=("RR_GATE",) if p["name"].startswith("Shut_") else ())
                    if ident:       # things that move in play hang on one root each; the game moves the root
                        if ident not in roots:
                            roots[ident] = spawn(unreal.StaticMeshActor, "MOVE_" + ident, "Play", L.PLAY.DYN[ident], tags=("RR_DYN", "D:" + ident))
                            roots[ident].static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
                        a.attach_to_actor(roots[ident], "", keep, keep, keep, False)
        task.enter_progress_frame(1, "Lights")
        for i, d in enumerate(L.LIGHTS):
            lamp(i + 1, d)
        for d in L.TEXTS:
            text(d)
        mood()
        task.enter_progress_frame(1, "Cameras")
        for c in L.CAMERAS:
            a = spawn(unreal.CameraActor, c["name"], "Cameras", c["p"], look_rotation(c["p"], c["look"]), ("RR_CAMERA", c["name"]))
            a.camera_component.set_field_of_view(c["fov"])
            a.camera_component.set_constraint_aspect_ratio(False)
        task.enter_progress_frame(1, "Dolls")
        for doll, nodes in L.DOLLS.items():
            for i, (place, p, yaw) in enumerate(nodes):
                spawn(unreal.TargetPoint, "%s_%d_%s" % (doll, i, place), "Dolls/" + doll, p, (0, yaw, 0),
                      ("RR_NODE", doll, "Step%d" % i, place))
            # one invisible root at the feet carries every part, so moving the root moves the doll
            root = spawn(unreal.StaticMeshActor, "DOLL_" + doll, "Dolls", nodes[0][1], (0, nodes[0][2], 0), ("RR_DOLL", doll))
            root.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            keep = unreal.AttachmentRule.KEEP_WORLD
            for part in L.DOLL_PARTS[doll]:
                a = block("DOLL_" + part["name"], "Dolls/%s/Parts" % doll, part["c"], part["s"], part["color"], part["shape"], solid=False, movable=True)
                a.attach_to_actor(root, "", keep, keep, keep, False)
        for i, p in enumerate(L.CHASE):
            spawn(unreal.TargetPoint, "Chase_%02d" % i, "Chase", p, tags=("RR_CHASE",))
        for i, (x, y, z, kind) in enumerate(L.ESCAPE):
            spawn(unreal.TargetPoint, "Escape_%02d_%s" % (i, kind), "Escape", (x, y, z), tags=("RR_ESCAPE", "Step%d" % i, kind))
        spawn(unreal.PlayerStart, "Start_Studio", "Studio", L.PLAYER["p"], (0, L.PLAYER["yaw"], 0))
        player()


def player():
    """The one who walks: a plain Character that redrooms_play.py drives. Nothing here needs a Blueprint or C++."""
    try:
        x, y, z, yaw = L.PLAY.START
        a = spawn(unreal.Character, "RR_Player", "Play", (x, y, z + 92), (0, yaw, 0), ("RR_PLAYER",))
        a.set_editor_property("auto_possess_player", unreal.AutoReceiveInput.PLAYER0)
        move = a.character_movement
        for k, v in (("max_walk_speed", 480.0), ("max_walk_speed_crouched", 240.0), ("jump_z_velocity", 400.0), ("air_control", .6)):
            move.set_editor_property(k, v)
        nav = move.get_editor_property("nav_agent_props")
        nav.set_editor_property("can_crouch", True)
        move.set_editor_property("nav_agent_props", nav)
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        world.get_world_settings().set_editor_property("default_game_mode", unreal.GameModeBase)
    except Exception as error:
        unreal.log_warning("RED ROOMS: the map is built, but the player could not be set up (%r)" % error)


def main():
    open_level()
    MESH.update({n: unreal.load_asset("/Engine/BasicShapes/" + n) for n in ("Cube", "Cylinder", "Sphere", "Cone")})
    pictures()
    parent = master()
    MAT.update({n: material(n, parent) for n in L.COLORS})
    build()
    made = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    saved = levels.save_current_level()
    if not saved:
        unreal.log_error("RED ROOMS: the level was built but not saved. Press Ctrl+S.")
    unreal.log("RED ROOMS: %d actors in %s" % (len(made), LEVEL))
    return len(made), saved


if __name__ == "__main__":
    main()
