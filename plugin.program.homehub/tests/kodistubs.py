"""Minimal fakes of Kodi's Python modules, enough to drive the plugin in tests."""
import sys
import types

LOG = []
ITEMS = []          # (url, ListItem, isFolder) added by the last listing
BUILTINS = []
NOTIFICATIONS = []
SETTINGS = {}
DIALOG_ANSWERS = []  # queued return values for Dialog().select/yesno/numeric
KEYBOARD_TEXT = [""]
PATHS = {"path": ".", "profile": "."}


def reset(**settings):
    del LOG[:], ITEMS[:], BUILTINS[:], NOTIFICATIONS[:], DIALOG_ANSWERS[:]
    SETTINGS.clear()
    SETTINGS.update({"backend": 0, "ha_url": "", "ha_token": "", "verify_ssl": True, "timeout": 5,
                     "show_sensors": True, "notify_actions": True, "confirm_unlock": True,
                     "cinema_enabled": True, "cinema_area": "", "cinema_play_level": 0,
                     "cinema_pause_level": 30, "cinema_restore": True, "cinema_min_minutes": 0})
    SETTINGS.update(settings)


# -- xbmc -------------------------------------------------------------------------
xbmc = types.ModuleType("xbmc")
xbmc.LOGDEBUG, xbmc.LOGINFO, xbmc.LOGWARNING, xbmc.LOGERROR = 0, 1, 2, 3
xbmc.log = lambda msg, level=0: LOG.append((level, msg))
xbmc.executebuiltin = lambda cmd, wait=False: BUILTINS.append(cmd)


class _Keyboard(object):
    def __init__(self, default="", heading=""):
        self.text = KEYBOARD_TEXT[0]

    def doModal(self):
        pass

    def isConfirmed(self):
        return bool(self.text)

    def getText(self):
        return self.text


class _Player(object):
    playing_video = True
    total_time = 7200

    def isPlayingVideo(self):
        return self.playing_video

    def getTotalTime(self):
        return self.total_time


class _Monitor(object):
    def abortRequested(self):
        return True

    def waitForAbort(self, t=0):
        return True


xbmc.Keyboard, xbmc.Player, xbmc.Monitor = _Keyboard, _Player, _Monitor

# -- xbmcaddon --------------------------------------------------------------------
xbmcaddon = types.ModuleType("xbmcaddon")


class _Addon(object):
    def __init__(self, id=None):
        pass

    def getAddonInfo(self, key):
        return {"id": "plugin.program.homehub", "name": "Home Hub", "icon": "icon.png"}.get(key, PATHS.get(key, ""))

    def getLocalizedString(self, i):
        return "#%d" % i

    def getSettingInt(self, k):
        return int(SETTINGS[k])

    def getSettingBool(self, k):
        return bool(SETTINGS[k])

    def getSettingString(self, k):
        return str(SETTINGS[k])

    def setSettingInt(self, k, v):
        SETTINGS[k] = v

    def setSettingString(self, k, v):
        SETTINGS[k] = v

    def openSettings(self):
        pass


xbmcaddon.Addon = _Addon

# -- xbmcvfs --------------------------------------------------------------------
xbmcvfs = types.ModuleType("xbmcvfs")
xbmcvfs.translatePath = lambda p: p

# -- xbmcgui --------------------------------------------------------------------
xbmcgui = types.ModuleType("xbmcgui")
xbmcgui.NOTIFICATION_ERROR = "error"


class _InfoTag(object):
    def __init__(self):
        self.plot = ""

    def setPlot(self, plot):
        self.plot = plot


class ListItem(object):
    def __init__(self, label="", label2=""):
        self.label, self.label2 = label, label2
        self.art, self.context = {}, []
        self.tag = _InfoTag()

    def setArt(self, art):
        self.art.update(art)

    def getVideoInfoTag(self):
        return self.tag

    def addContextMenuItems(self, items):
        self.context.extend(items)


class Dialog(object):
    def _answer(self, default):
        return DIALOG_ANSWERS.pop(0) if DIALOG_ANSWERS else default

    def select(self, heading, options, preselect=-1, **kw):
        self.last_options = options
        Dialog.last_select = (heading, list(options))
        return self._answer(-1)

    def yesno(self, *a, **kw):
        return self._answer(True)

    def numeric(self, *a, **kw):
        return self._answer("")

    def ok(self, heading, message):
        NOTIFICATIONS.append(("ok", message))

    def textviewer(self, heading, text):
        NOTIFICATIONS.append(("text", text))

    def notification(self, heading, message, icon=None, time=0):
        NOTIFICATIONS.append((icon, message))


xbmcgui.ListItem, xbmcgui.Dialog = ListItem, Dialog

# -- xbmcplugin -----------------------------------------------------------------
xbmcplugin = types.ModuleType("xbmcplugin")
xbmcplugin.addDirectoryItem = lambda handle, url, li, isFolder=False: ITEMS.append((url, li, isFolder))
xbmcplugin.endOfDirectory = lambda *a, **kw: None
xbmcplugin.setPluginCategory = lambda *a: None
xbmcplugin.setContent = lambda *a: None
xbmcplugin.addSortMethod = lambda *a, **kw: None
xbmcplugin.SORT_METHOD_UNSORTED = 40

for _m in (xbmc, xbmcaddon, xbmcgui, xbmcplugin, xbmcvfs):
    sys.modules[_m.__name__] = _m

reset()
