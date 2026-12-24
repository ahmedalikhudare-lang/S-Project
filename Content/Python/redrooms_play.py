"""Plays RED ROOMS while the factory level runs with Play in the editor.

Nights 1 to 4, at the desk:  A / W / D look left / up / right (S looks back at the screens),
E opens the cameras and 1..7 picks one, hold Space to close your eyes, hold H to hide.
For the father, take your hands off the keyboard and the mouse.
K turns your real camera and microphone on or off (needs the RedRoomsSense plugin built): then closing
your real eyes, leaving the picture and keeping still and quiet do what Space, H and hands-off do.
PageUp skips to the next night (for testing).
Night 5, in the factory:  W A S D walk, mouse looks, Shift runs, Space jumps, C or Ctrl crouches.

It only drives the player that the map builder placed (RR_Player).
The rules themselves are in redrooms_map/night.py and redrooms_map/game.py."""
import math
import os
import sys

import unreal

LEVEL = "L_Factory_Greybox"
S = dict(world="", mode="", error=False, night=1)
KEYS = {}
LOOK = {"front": (0, -4), "left": (-90, 0), "right": (90, 0), "up": (25, 17)}
BLACK = unreal.LinearColor(0, 0, 0, 1)


def _key(name):
    if name not in KEYS:
        k = unreal.Key()
        try:
            k.set_editor_property("key_name", name)
        except Exception:
            k.import_text(name)
        KEYS[name] = k
    return KEYS[name]


def _tagged(world, tag):
    return unreal.GameplayStatics.get_all_actors_with_tag(world, tag)


def _begin(world):
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    for m in [m for m in sys.modules if m.startswith("redrooms_map")]:
        del sys.modules[m]
    from redrooms_map import game, layout, night
    S.update(L=layout, game_mod=game, night_mod=night, dyn={}, dolls={}, cams={}, hud="", flash="", until=0.0, clock=0.0, was={})
    for a in _tagged(world, "RR_DYN"):
        for t in a.tags:
            if str(t).startswith("D:"):
                S["dyn"][str(t)[2:]] = a
    for a in _tagged(world, "RR_DOLL"):
        for t in a.tags:
            if str(t) in layout.DOLLS:
                S["dolls"][str(t)] = a
    for a in _tagged(world, "RR_CAMERA"):
        for i, c in enumerate(layout.CAMERAS):
            if a.actor_has_tag(c["name"]):
                S["cams"][i] = a
    unreal.log("RED ROOMS: play started, %d dolls, %d cameras, %d moving things" % (len(S["dolls"]), len(S["cams"]), len(S["dyn"])))
    _night(S["night"])


def _night(n):
    """Starts night n: 1 to 4 at the desk, 5 on foot in the factory."""
    S.update(night=n, flash="", hud="", wait=0.0, face=None)
    if n >= 5:
        S.update(mode="run", game=S["game_mod"].Game(S["L"]), space=False, crouch=False, fast=None, placed=False, seen=0, chat="")
    else:
        S.update(mode="desk", desk=S["night_mod"].Night(S["L"], n), look="front", mon=False, cam=0, stat=dict(clock="12 AM", power=100, viewers=0), cues=set(), placed=False, poll="", signal=True)


def _sense(world, pc):
    """What the real camera and microphone see: (eyes closed, hidden, moving or loud), or None while they are off.

    Nothing here can lose the night by itself: with no plugin, no camera or a camera that stopped, the keys rule."""
    kind = getattr(unreal, "RedRoomsSenseSubsystem", None)
    if kind is None:
        if _pressed(pc, "K"):
            S["flash"], S["until"] = "NO SENSOR: BUILD THE RedRoomsSense PLUGIN FIRST", S["clock"] + 4
        return None
    game = unreal.GameplayStatics.get_game_instance(world)
    if S.get("sensor_of") != game:       # the subsystem that belongs to this run of the game
        S.update(sensor_of=game, sensor=next((o for o in unreal.ObjectIterator(kind) if o.get_outer() == game), None), sense=False)
    sub = S["sensor"]
    if not sub:
        return None
    if _pressed(pc, "K"):
        S["sense"] = not S.get("sense")
        if S["sense"]:
            S["sense"] = bool(sub.start_sense(0))
        else:
            sub.stop_sense()
        S["flash"], S["until"] = "CAMERA ON" if S["sense"] else "CAMERA OFF (KEYS ONLY)", S["clock"] + 3
    if not S.get("sense"):
        return None
    st = sub.get_state()
    get = st.get_editor_property
    if not get("camera_ok"):
        return None
    return (bool(get("eyes_closed")) and bool(get("face_visible")), not get("face_visible"), bool(get("moving")) or (bool(get("mic_ok")) and bool(get("speaking"))))


def _pressed(pc, name):
    """True on the frame the key goes down."""
    down = pc.is_input_key_down(_key(name))
    was, S["was"][name] = S["was"].get(name, False), down
    return down and not was


def _put(actor, x, y, z, yaw):
    actor.set_actor_location_and_rotation(unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)


def _desk(world, pc, pawn, dt):
    L, stat = S["L"], S["stat"]
    fade = unreal.GameplayStatics.get_player_camera_manager(world, 0)
    if not S["placed"]:        # sit down: crouched on the chair the eyes are at a sitting height
        S["placed"] = True
        pawn.set_actor_location(unreal.Vector(L.PLAYER["p"][0], L.PLAYER["p"][1], 110), False, True)
        pawn.crouch()
        pc.set_view_target_with_blend(pawn)
    if S["desk"].over:          # the end of a night: wait, then the same night again or the next one
        S["wait"] -= dt
        if S["wait"] <= 0:
            fade.set_manual_camera_fade(0, BLACK, False)
            _night(S["night"] + 1 if S["desk"].over == "won" else S["night"])
        return
    moved = abs(sum(pc.get_input_mouse_delta())) > .5
    for key, side in (("A", "left"), ("W", "up"), ("D", "right"), ("S", "front")):
        if _pressed(pc, key):
            S["look"], S["mon"], moved = "front" if S["look"] == side else side, False, True
    if _pressed(pc, "E"):
        S["mon"], S["look"], moved = not S["mon"], "front", True
    for i, name in enumerate(("One", "Two", "Three", "Four", "Five", "Six", "Seven")):
        if _pressed(pc, name):
            S["mon"], S["cam"], moved = True, i, True
    if _pressed(pc, "PageUp"):
        _night(S["night"] + 1)
        return
    eyes, hide = pc.is_input_key_down(_key("SpaceBar")), pc.is_input_key_down(_key("H"))
    real = _sense(world, pc)
    if real:
        eyes, hide, moved = eyes or real[0], hide or real[1], moved or real[2]
    if hide != S["was"].get("hide", False):
        S["was"]["hide"], moved = hide, True
    if hide or stat["power"] <= 0:
        S["mon"] = False
    for c in S["desk"].step(dt, moved, S["mon"], S["cam"], hide, eyes):
        if c[0] == "doll" and c[1] in S["dolls"]:
            _put(S["dolls"][c[1]], c[2], c[3], c[4], c[5])
        elif c[0] in stat:
            stat[c[0]] = c[1]
        elif c[0] == "cue":
            (S["cues"].add if c[2] else S["cues"].discard)(c[1].upper())
        elif c[0] == "poll":
            S["poll"] = c[1] if c[3] else ""
        elif c[0] == "signal":
            S["signal"] = c[1]
        elif c[0] == "hud":
            S["hud"] = c[1]
        elif c[0] == "flash":
            S["flash"], S["until"] = c[1], S["clock"] + 2.5
        elif c[0] == "scare":
            if c[1] in S["dolls"]:
                _put(S["dolls"][c[1]], c[2], c[3], c[4], c[5])
            S.update(mon=False, look="front", flash=c[6] + "   (the night starts again)", until=S["clock"] + 4, wait=4.0, hud="")
            eyes = hide = False
        elif c[0] == "win":
            S.update(mon=False, wait=5.0, hud="", until=S["clock"] + 5,
                     flash="6 AM. NIGHT %d IS OVER." % S["night"] if S["night"] < 4 else "THE SITE PULLED YOU IN. RUN.")
    # what the player sees
    target = S["cams"].get(S["cam"]) if S["mon"] else pawn
    if target and S.get("view") != target:
        S["view"] = target
        pc.set_view_target_with_blend(target)
    yaw, pitch = LOOK[S["look"]]
    pc.set_control_rotation(unreal.Rotator(roll=0, pitch=-60 if hide else 12 if S["desk"].over == "lost" else pitch, yaw=yaw))
    sound_only = S["mon"] and (S["cam"] == 6 or not S["signal"])
    fade.set_manual_camera_fade(1.0 if eyes or sound_only else .6 if hide else 0.0, BLACK, False)
    line = "NIGHT %d    %s    POWER %d%%    %s WATCHING%s" % (S["night"], stat["clock"], stat["power"], format(stat["viewers"], ","), "    CAM 00: YOU" if real else "")
    if S["mon"]:
        line += "\nredrooms.onion/live    CAM %d%s    (1-7 change, E closes)" % (S["cam"] + 1, "  NO SIGNAL" if not S["signal"] else "  AUDIO ONLY" if sound_only else "")
    if S["poll"]:
        line += "\n*** " + S["poll"] + " ***"
    if S["cues"]:
        line += "\n>>> SOMETHING IS AT THE DESK: %s <<<" % ", ".join(sorted(S["cues"]))
    _show(world, line + ("\n" + S["hud"] if S["hud"] else ""))


def _run(world, pc, pawn, dt):
    game = S["game"]
    if not S["placed"]:
        S["placed"] = True
        x, y, z, yaw = S["L"].PLAY.START
        pawn.un_crouch()
        pawn.set_actor_location(unreal.Vector(x, y, z + 92), False, True)
        pc.set_control_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        pc.set_view_target_with_blend(pawn)
        unreal.GameplayStatics.get_player_camera_manager(world, 0).set_manual_camera_fade(0, BLACK, False)
    loc = pawn.get_actor_location()
    half = pawn.capsule_component.get_scaled_capsule_half_height()
    low = half < 60
    down = lambda n: pc.is_input_key_down(_key(n))      # noqa: E731
    rot = pc.get_control_rotation()
    mx, my = pc.get_input_mouse_delta()
    pitch = (rot.pitch + 180) % 360 - 180
    yaw = rot.yaw + mx * .12
    pc.set_control_rotation(unreal.Rotator(roll=0, pitch=max(-85, min(85, pitch + my * .12)), yaw=yaw))
    a = math.radians(yaw)
    pawn.add_movement_input(unreal.Vector(math.cos(a), math.sin(a), 0), float(down("W")) - float(down("S")))
    pawn.add_movement_input(unreal.Vector(-math.sin(a), math.cos(a), 0), float(down("D")) - float(down("A")))
    fast = down("LeftShift")
    if fast != S["fast"]:
        S["fast"] = fast
        pawn.character_movement.set_editor_property("max_walk_speed", 720.0 if fast else 480.0)
    space = down("SpaceBar")
    if space and not S["space"]:
        pawn.jump()
    S["space"] = space
    want = down("C") or down("LeftControl") or game.low(loc.x, loc.y, loc.z - half)
    if want != S["crouch"]:
        S["crouch"] = want
        pawn.crouch() if want else pawn.un_crouch()
    for c in game.step(dt, loc.x, loc.y, loc.z - half, low):
        actor = S["dyn"].get(c[1]) if c[0] in ("move", "gone") else None
        if c[0] == "move" and actor:
            _put(actor, c[2], c[3], c[4], c[5])
        elif c[0] == "gone" and actor:
            actor.set_actor_location(unreal.Vector(0, 0, -100000), False, True)
        elif c[0] == "tp":
            pawn.set_actor_location(unreal.Vector(c[1], c[2], c[3] + 92), False, True)
            pc.set_control_rotation(unreal.Rotator(roll=0, pitch=0, yaw=c[4]))
        elif c[0] == "hud":
            S["hud"] = c[1]
        elif c[0] == "flash":
            S["flash"], S["until"] = c[1], S["clock"] + 2.5
        elif c[0] == "viewers":
            S["seen"] = c[1]
        elif c[0] == "chat":
            S["chat"] = c[1]
    _show(world, "NIGHT 5    LIVE    %s WATCHING    chat: %s\n%s" % (format(S["seen"], ","), S["chat"], S["hud"]))


def _show(world, text):
    if S["clock"] < S["until"]:
        text += "\n\n        " + S["flash"]
    unreal.SystemLibrary.print_string(world, text, True, False, unreal.LinearColor(1, .85, .3, 1), .25, "rr_hud")


def _tick(dt):
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    path = world.get_path_name() if world else ""
    if LEVEL not in path:
        S.update(world="", mode="", error=False, view=None)
        return
    if S["world"] != path or not S["mode"]:
        S.update(world=path, view=None)
        _begin(world)
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    pawn = pc.get_controlled_pawn() if pc else None
    if not pawn or not pawn.actor_has_tag("RR_PLAYER"):
        return
    dt = min(dt, .05)
    S["clock"] += dt
    (_desk if S["mode"] == "desk" else _run)(world, pc, pawn, dt)


def tick(dt):
    try:
        _tick(dt)
    except Exception as error:      # one report, then quiet until Play is pressed again
        if not S["error"]:
            S["error"] = True
            unreal.log_error("RED ROOMS play: %r" % error)


if not getattr(unreal, "_rr_play", None):
    unreal._rr_play = unreal.register_slate_post_tick_callback(lambda dt: sys.modules[__name__].tick(dt) if __name__ in sys.modules else None)
