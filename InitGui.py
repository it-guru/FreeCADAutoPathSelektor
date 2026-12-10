import os
import FreeCAD as App
import FreeCADGui as Gui

try:
    from PySide6 import QtCore, QtWidgets
except ImportError:
    from PySide2 import QtCore, QtWidgets

import edge_loop_selector


CMD_NAME = "AutoPathSelector_SelectChain"
TOOLBAR_NAME = "custom1"
DEFAULT_SHORTCUT = "Alt+A"


def _package_dir():
    return os.path.dirname(os.path.abspath(__file__))


def _icon_path():
    return os.path.join(_package_dir(), "resources", "AutoPathSelektor3Dview.svg")


class SelectConnectedChainCommand:
    def GetResources(self):
        return {
            "Pixmap": _icon_path(),
            "MenuText": "Select Connected Sketch Edges",
            "ToolTip": "Select connected coplanar sketch edges in 3D view",
            "Accel": DEFAULT_SHORTCUT,
        }

    def IsActive(self):
        return App.ActiveDocument is not None

    def Activated(self):
        edge_loop_selector.select_connected_loop()


def _ensure_shortcut(cmd_name, shortcut):
    # Only set shortcut if no custom shortcut is already configured for this command
    grp = App.ParamGet("User parameter:BaseApp/Preferences/Shortcut")
    if not grp.HasGroup(cmd_name):
        pass
    existing = grp.GetString(cmd_name, "")
    if not existing:
        grp.SetString(cmd_name, shortcut)


def _ensure_partdesign_toolbar(cmd_name, toolbar_name):
    # Configure custom toolbar in PartDesign user workbench parameters if absent
    wb_grp = App.ParamGet("User parameter:BaseApp/Workbench/PartDesignWorkbench/Toolbar")
    tb_grp = wb_grp.GetGroup(toolbar_name)
    if not tb_grp.HasKey("Name"):
        tb_grp.SetString("Name", toolbar_name)
    if not tb_grp.HasKey(cmd_name):
        tb_grp.SetString(cmd_name, "FreeCAD")


def _attach_toolbar_live(cmd_name, toolbar_name):
    mw = Gui.getMainWindow()
    if mw is None:
        return

    tb = mw.findChild(QtWidgets.QToolBar, toolbar_name)
    if tb is None:
        tb = mw.addToolBar(toolbar_name)
        tb.setObjectName(toolbar_name)
        tb.setWindowTitle(toolbar_name)

    action = Gui.Command.get(cmd_name).action() if Gui.Command.get(cmd_name) else None
    if action is not None and action not in tb.actions():
        tb.addAction(action)


Gui.addCommand(CMD_NAME, SelectConnectedChainCommand())
_ensure_shortcut(CMD_NAME, DEFAULT_SHORTCUT)
_ensure_partdesign_toolbar(CMD_NAME, TOOLBAR_NAME)
QtCore.QTimer.singleShot(500, lambda: _attach_toolbar_live(CMD_NAME, TOOLBAR_NAME))

