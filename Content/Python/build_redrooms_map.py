"""Builds the whole grey-box map in its own level.

In the editor: Tools > Execute Python Script > this file. (Needs the "Python Editor Script Plugin".)
It never opens or changes MainRoom for writing. Running it again removes only what it built itself.
"""
import importlib
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from redrooms_map import layout as L  # noqa: E402

importlib.reload(L)

LEVEL = "/Game/RedRooms/Maps/L_Factory_Greybox"
MATS = "/Game/RedRooms/Materials/Greybox"
TAG = "RR_GREYBOX"
DOLL_COLORS = {"Father": "red", "Mother": "pink", "Child": "blue"}
LIGHT_COLORS = {"red": (255, 40, 25), "warm": (255, 190, 120), "sick": (215, 225, 120), "blue_cold": (120, 165, 255)}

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


def material(name):
    path = MATS + "/MI_GB_" + name
    if assets.does_asset_exist(path):
        return assets.load_asset(path)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "MI_GB_" + name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    lib = unreal.MaterialEditingLibrary
    lib.set_material_instance_parent(m, unreal.load_asset("/Engine/BasicShapes/BasicShapeMaterial"))
    lib.set_material_instance_vector_parameter_value(m, "Color", unreal.LinearColor(*L.COLORS[name], 1.0))
    lib.update_material_instance(m)
    assets.save_loaded_asset(m)
    return m


def block(name, folder, c, s, color, shape="Cube", rot=(0, 0, 0), solid=True, movable=False, tags=()):
    a = spawn(unreal.StaticMeshActor, name, folder, c, rot, tags)
    comp = a.static_mesh_component
    if movable:
        comp.set_mobility(unreal.ComponentMobility.MOVABLE)
    comp.set_static_mesh(MESH[shape])
    comp.set_material(0, MAT[color])
    a.set_actor_scale3d(unreal.Vector(s[0] / 100.0, s[1] / 100.0, s[2] / 100.0))
    if not solid:
        comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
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
    c.set_cast_shadows(spot)      # one shadow light in the whole map keeps it cheap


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
        for name in L.ROOMS:
            task.enter_progress_frame(1, name)
            for part, c, s, color in L.walls(name):
                block("%s_%s" % (name, part), name + "/Shell", c, s, color)
            for p in L.PIECES:
                if p["room"] == name:
                    block("%s_%s" % (name, p["name"]), name + "/Props", p["c"], p["s"], p["color"], p["shape"],
                          (p["rot"][0], p["rot"][1], -p["rot"][2]), p["solid"])
        task.enter_progress_frame(1, "Lights")
        for i, d in enumerate(L.LIGHTS):
            lamp(i + 1, d)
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
            w, h = L.DOLL_SIZE[doll]
            p = nodes[0][1]
            body = block("DOLL_" + doll, "Dolls", (p[0], p[1], p[2] + h * .4), (w, w * .6, h * .8), DOLL_COLORS[doll],
                         rot=(0, nodes[0][2], 0), solid=False, movable=True, tags=("RR_DOLL", doll))
            head = block("DOLL_%s_Head" % doll, "Dolls", (p[0], p[1], p[2] + h * .9), (h * .2,) * 3, "cream", "Sphere",
                         solid=False, movable=True)
            keep = unreal.AttachmentRule.KEEP_WORLD
            head.attach_to_actor(body, "", keep, keep, keep, False)
        for i, p in enumerate(L.CHASE):
            spawn(unreal.TargetPoint, "Chase_%02d" % i, "Chase", p, tags=("RR_CHASE",))
        spawn(unreal.PlayerStart, "Start_Studio", "Studio", L.PLAYER["p"], (0, L.PLAYER["yaw"], 0))


open_level()
MESH = {n: unreal.load_asset("/Engine/BasicShapes/" + n) for n in ("Cube", "Cylinder", "Sphere", "Cone")}
MAT = {n: material(n) for n in L.COLORS}
build()
made = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
if not levels.save_current_level():
    unreal.log_error("RED ROOMS: the level was built but not saved. Press Ctrl+S.")
unreal.log("RED ROOMS: %d actors in %s" % (len(made), LEVEL))
