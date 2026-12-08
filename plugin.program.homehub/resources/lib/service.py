"""Background service: cinema mode.

When video playback starts the configured lights are snapshotted and dimmed;
pausing brings them up a little, stopping restores exactly how they were.
"""
import queue
import threading

import xbmc
import xbmcaddon
import xbmcvfs

from . import actions
from .backends import BackendError, create_backend

ADDON_ID = "plugin.program.homehub"


def log(msg, level=xbmc.LOGINFO):
    xbmc.log("[%s service] %s" % (ADDON_ID, msg), level)


class CinemaPlayer(xbmc.Player):
    def __init__(self):
        super(CinemaPlayer, self).__init__()
        self.active = False
        self.jobs = queue.Queue()
        threading.Thread(target=self._worker, name="homehub-cinema", daemon=True).start()

    def _worker(self):
        while True:
            what, fn = self.jobs.get()
            if fn is None:
                return
            try:
                fn()
            except BackendError as e:
                log("%s failed: %s" % (what, e), xbmc.LOGWARNING)
            except Exception as e:  # never let the service die
                log("%s crashed: %r" % (what, e), xbmc.LOGERROR)

    def shutdown(self):
        self.jobs.put(("stop", None))

    # Settings are read fresh on every event so changes apply immediately.
    def _settings(self):
        addon = xbmcaddon.Addon(ADDON_ID)
        return addon, {
            "enabled": addon.getSettingBool("cinema_enabled"),
            "area": addon.getSettingString("cinema_area"),
            "play": addon.getSettingInt("cinema_play_level"),
            "pause": addon.getSettingInt("cinema_pause_level"),
            "restore": addon.getSettingBool("cinema_restore"),
            "min_minutes": addon.getSettingInt("cinema_min_minutes"),
        }

    def _backend(self, addon):
        return create_backend(
            addon.getSettingInt("backend"), xbmcvfs.translatePath(addon.getAddonInfo("profile")),
            ha_url=addon.getSettingString("ha_url"), ha_token=addon.getSettingString("ha_token"),
            verify_ssl=addon.getSettingBool("verify_ssl"), timeout=addon.getSettingInt("timeout") or 10)

    def _run(self, what, fn):
        # Network calls run in order on one worker so playback never stutters.
        self.jobs.put((what, fn))

    def _lights(self, backend, area):
        return actions.cinema_lights(backend.devices(), area)

    # -- player callbacks ----------------------------------------------------------
    def onAVStarted(self):
        addon, s = self._settings()
        if not s["enabled"] or not self.isPlayingVideo():
            return
        try:
            total = self.getTotalTime()
        except RuntimeError:
            total = 0
        if s["min_minutes"] and 0 < total < s["min_minutes"] * 60:
            log("skipping short video (%ds)" % total)
            return

        snapshot = s["restore"] and not self.active
        self.active = True

        def start():
            backend = self._backend(addon)
            n = actions.cinema_start(backend, backend.devices(), s["area"], s["play"], snapshot=snapshot)
            log("cinema mode on, %d light(s) set to %d%%" % (n, s["play"]))
        self._run("start", start)

    def onPlayBackPaused(self):
        if not self.active:
            return
        addon, s = self._settings()

        def pause():
            backend = self._backend(addon)
            actions.dim_lights(backend, self._lights(backend, s["area"]), s["pause"])
        self._run("pause", pause)

    def onPlayBackResumed(self):
        if not self.active:
            return
        addon, s = self._settings()

        def resume():
            backend = self._backend(addon)
            actions.dim_lights(backend, self._lights(backend, s["area"]), s["play"])
        self._run("resume", resume)

    def onPlayBackStopped(self):
        self._finish()

    def onPlayBackEnded(self):
        self._finish()

    def onPlayBackError(self):
        self._finish()

    def _finish(self):
        if not self.active:
            return
        self.active = False
        addon, s = self._settings()
        if not s["restore"]:
            return

        def restore():
            actions.cinema_restore(self._backend(addon))
            log("lights restored")
        self._run("restore", restore)


def run():
    monitor = xbmc.Monitor()
    player = CinemaPlayer()
    log("started")
    while not monitor.abortRequested():
        if monitor.waitForAbort(10):
            break
    player.shutdown()
    del player
    log("stopped")
