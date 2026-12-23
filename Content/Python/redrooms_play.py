"""Plays the RED ROOMS rules while the factory level runs with Play in the editor.

W A S D walk, mouse looks, Shift runs, Space jumps, C or Ctrl crouches (vents make you crouch by themselves).
It only drives the player that the map builder placed (RR_Player); with any other pawn it just judges.
The rules themselves are in redrooms_map/game.py."""
import math
import os
import sys

import unreal

LEVEL = "L_Factory_Greybox"
S = dict(world="", game=None, error=False)
KEYS = {}


def _key(name):
    if name not in KEYS:
        k = unreal.Key()
        try:
            k.set_editor_property("key_name", name)
        except Exception:
            k.import_text(name)
        KEYS[name] = k
    return KEYS[name]


def _begin(world):
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    for m in [m for m in sys.modules if m.startswith("redrooms_map")]:
        del sys.modules[m]
    from redrooms_map import game, layout
    S.update(game=game.Game(layout), dyn={}, hud="", flash="", until=0.0, clock=0.0, space=False, crouch=False, fast=None)
    for a in unreal.GameplayStatics.get_all_actors_with_tag(world, "RR_DYN"):
        for t in a.tags:
            if str(t).startswith("D:"):
                S["dyn"][str(t)[2:]] = a
    unreal.log("RED ROOMS: play started, %d moving things" % len(S["dyn"]))


def _tick(dt):
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    path = world.get_path_name() if world else ""
    if LEVEL not in path:
        S.update(world="", game=None, error=False)
        return
    if S["world"] != path or S["game"] is None:
        S["world"] = path
        _begin(world)
    game, stat = S["game"], unreal.GameplayStatics
    pc = stat.get_player_controller(world, 0)
    pawn = pc.get_controlled_pawn() if pc else None
    if not pawn:
        return
    dt = min(dt, .05)
    S["clock"] += dt
    loc = pawn.get_actor_location()
    half, low, mine = 88.0, False, pawn.actor_has_tag("RR_PLAYER")
    if mine:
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
        if c[0] == "move":
            actor = S["dyn"].get(c[1])
            if actor:
                actor.set_actor_location_and_rotation(unreal.Vector(c[2], c[3], c[4]), unreal.Rotator(roll=0, pitch=0, yaw=c[5]), False, True)
        elif c[0] == "gone":
            actor = S["dyn"].get(c[1])
            if actor:
                actor.set_actor_location(unreal.Vector(0, 0, -100000), False, True)
        elif c[0] == "tp":
            pawn.set_actor_location(unreal.Vector(c[1], c[2], c[3] + 92), False, True)
            pc.set_control_rotation(unreal.Rotator(roll=0, pitch=0, yaw=c[4]))
        elif c[0] == "hud":
            S["hud"] = c[1]
        elif c[0] == "flash":
            S["flash"], S["until"] = c[1], S["clock"] + 2.5
    text = S["hud"] + ("\n\n        " + S["flash"] if S["clock"] < S["until"] else "")
    unreal.SystemLibrary.print_string(world, text, True, False, unreal.LinearColor(1, .85, .3, 1), .25, "rr_hud")


def tick(dt):
    try:
        _tick(dt)
    except Exception as error:      # one report, then quiet until Play is pressed again
        if not S["error"]:
            S["error"] = True
            unreal.log_error("RED ROOMS play: %r" % error)


if not getattr(unreal, "_rr_play", None):
    unreal._rr_play = unreal.register_slate_post_tick_callback(lambda dt: sys.modules[__name__].tick(dt) if __name__ in sys.modules else None)
