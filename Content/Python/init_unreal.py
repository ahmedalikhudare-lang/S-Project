# RED ROOMS: runs when the editor starts. Adds Tools > "Build RED ROOMS map".
# BuildMap.bat also sets RR_BUILD_MAP, which builds the map once by itself.
import os

import unreal

COMMAND = "import runpy, os; runpy.run_path(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()), 'Python', 'build_redrooms_map.py'), run_name='__main__')"


def _menu():
    menus = unreal.ToolMenus.get()
    menu = menus.find_menu("LevelEditor.MainMenu.Tools")
    if menu:
        entry = unreal.ToolMenuEntryExtensions.init_menu_entry(
            "RedRooms", "BuildRedRoomsMap", "Build RED ROOMS map", "Builds the map again in its own level",
            unreal.ToolMenuStringCommandType.PYTHON, "", "import unreal; " + COMMAND)
        menu.add_menu_entry("RedRooms", entry)
        menus.refresh_all_widgets()


def _build_once():
    state = {"wait": 0.0}

    def tick(seconds):
        # waits until the project's files are known, then a little more for the editor to settle
        if unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets():
            return
        state["wait"] += seconds
        if state["wait"] < 3:
            return
        unreal.unregister_slate_post_tick_callback(state["handle"])
        try:
            exec(COMMAND, {"unreal": unreal})
            text = "الماب انبنى. اضغط Ctrl+S للتأكيد."
        except Exception as error:
            unreal.log_error("RED ROOMS: %s" % error)
            text = "الماب ما انبنى:\n%s" % error
        unreal.EditorDialog.show_message("RED ROOMS", text, unreal.AppMsgType.OK)

    state["handle"] = unreal.register_slate_post_tick_callback(tick)


try:
    import redrooms_play  # noqa: F401  (the rules run by themselves whenever the factory level is played)
except Exception as _error:
    unreal.log_warning("RED ROOMS play: %s" % _error)
try:
    _menu()
except Exception as _error:
    unreal.log_warning("RED ROOMS menu: %s" % _error)
if os.environ.pop("RR_BUILD_MAP", ""):
    _build_once()
