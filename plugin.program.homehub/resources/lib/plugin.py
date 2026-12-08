"""Kodi plugin UI: home dashboard, rooms, device types, routines and controls."""
import json
import os
import sys
from urllib.parse import parse_qsl, urlencode

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin
import xbmcvfs

from . import actions, commands
from .backends import BackendError, create_backend
from .devices import DOMAINS, DOMAIN_NAMES, READ_ONLY_DOMAINS, Device

ADDON = xbmcaddon.Addon()
ADDON_ID = ADDON.getAddonInfo("id")
ADDON_NAME = ADDON.getAddonInfo("name")
ADDON_PATH = xbmcvfs.translatePath(ADDON.getAddonInfo("path"))
PROFILE = xbmcvfs.translatePath(ADDON.getAddonInfo("profile"))
MEDIA = os.path.join(ADDON_PATH, "resources", "media")
FAVORITES_FILE = os.path.join(PROFILE, "favorites.json")

ON_COLOR = "FFFFC107"
OFF_COLOR = "FF9E9E9E"
ALERT_COLOR = "FFFF5252"


def L(string_id):
    return ADDON.getLocalizedString(string_id)


# -- helpers --------------------------------------------------------------------
def get_backend():
    return create_backend(
        ADDON.getSettingInt("backend"), PROFILE,
        ha_url=ADDON.getSettingString("ha_url"),
        ha_token=ADDON.getSettingString("ha_token"),
        verify_ssl=ADDON.getSettingBool("verify_ssl"),
        timeout=ADDON.getSettingInt("timeout") or 10)


def notify(message, error=False):
    xbmcgui.Dialog().notification(ADDON_NAME, message,
                                  xbmcgui.NOTIFICATION_ERROR if error else icon("home"), 3000)


def icon(name):
    path = os.path.join(MEDIA, name + ".png")
    return path if os.path.exists(path) else ADDON.getAddonInfo("icon")


def device_icon(dev):
    domain = dev.domain if os.path.exists(os.path.join(MEDIA, dev.domain + "_on.png")) else "device"
    return icon("%s_%s" % (domain, "on" if dev.is_on and dev.available else "off"))


def load_favorites():
    try:
        with open(FAVORITES_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def save_favorites(favs):
    if not os.path.isdir(PROFILE):
        os.makedirs(PROFILE)
    with open(FAVORITES_FILE, "w") as f:
        json.dump(favs, f)


def visible(dev):
    if dev.entity_id.startswith("scene." + actions.CINEMA_SCENE_ID):
        return False
    if dev.domain in READ_ONLY_DOMAINS and not ADDON.getSettingBool("show_sensors"):
        return False
    return dev.domain in DOMAIN_NAMES or dev.domain in ("scene", "script")


class Plugin(object):
    def __init__(self, argv):
        self.base = argv[0]
        self.handle = int(argv[1]) if len(argv) > 1 and argv[1].lstrip("-").isdigit() else -1
        self.params = dict(parse_qsl(argv[2][1:])) if len(argv) > 2 else {}
        self._backend = None
        self._devices = None

    # -- data -------------------------------------------------------------------
    @property
    def backend(self):
        if self._backend is None:
            self._backend = get_backend()
        return self._backend

    @property
    def devices(self):
        if self._devices is None:
            self._devices = sorted(self.backend.devices(), key=lambda d: d.name.lower())
        return self._devices

    def device(self, entity_id):
        for d in self.devices:
            if d.entity_id == entity_id:
                return d
        raise BackendError("Device %s not found" % entity_id)

    def url(self, **kwargs):
        return self.base + "?" + urlencode(kwargs)

    # -- routing ----------------------------------------------------------------
    def run(self):
        action = self.params.get("action", "home")
        handler = getattr(self, "do_" + action, None)
        if handler is None:
            xbmc.log("[%s] unknown action %s" % (ADDON_ID, action), xbmc.LOGWARNING)
            return
        try:
            handler()
        except BackendError as e:
            xbmc.log("[%s] %s" % (ADDON_ID, e), xbmc.LOGERROR)
            if self.is_listing(action):
                self.error_listing(str(e))
            else:
                notify(str(e), error=True)

    @staticmethod
    def is_listing(action):
        return action in ("home", "favorites", "rooms", "room", "type", "routines", "everything")

    # -- listing building blocks -----------------------------------------------
    def add_folder(self, label, url, art="home", label2="", plot=""):
        li = xbmcgui.ListItem(label, label2)
        li.setArt({"icon": icon(art), "thumb": icon(art)})
        li.getVideoInfoTag().setPlot(plot or label2)
        xbmcplugin.addDirectoryItem(self.handle, url, li, isFolder=True)

    def add_action(self, label, url, art="home", plot="", context=None):
        li = xbmcgui.ListItem(label)
        li.setArt({"icon": icon(art), "thumb": icon(art)})
        li.getVideoInfoTag().setPlot(plot)
        if context:
            li.addContextMenuItems(context)
        xbmcplugin.addDirectoryItem(self.handle, url, li, isFolder=False)

    def add_devices(self, devices, show_area=True):
        favs = set(load_favorites())
        for dev in devices:
            status = dev.status_text()
            color = ON_COLOR if dev.is_on else (ALERT_COLOR if not dev.available or status == "SMOKE!"
                                                else OFF_COLOR)
            name = dev.name
            if show_area and dev.area and not name.lower().startswith(dev.area.lower()):
                name = "%s [COLOR %s]· %s[/COLOR]" % (name, OFF_COLOR, dev.area)
            label = "%s   [COLOR %s]%s[/COLOR]" % (name, color, status)
            li = xbmcgui.ListItem(label, status)
            thumb = device_icon(dev)
            if dev.domain in ("camera", "media_player"):
                thumb = self.backend.image_url(dev) or thumb
            li.setArt({"icon": device_icon(dev), "thumb": thumb})
            plot = ["[B]%s[/B]" % dev.name, status]
            if dev.area:
                plot.append("Room: %s" % dev.area)
            if dev.primary_action_label():
                plot.append("\nClick: %s  ·  Menu/long-press: more controls" % dev.primary_action_label())
            li.getVideoInfoTag().setPlot("\n".join(plot))
            ctx = [("Controls…", "RunPlugin(%s)" % self.url(action="controls", id=dev.entity_id))]
            if dev.entity_id in favs:
                ctx.append(("Unpin from Home Hub favourites", "RunPlugin(%s)" % self.url(action="fav", id=dev.entity_id, op="del")))
            else:
                ctx.append(("Pin to Home Hub favourites", "RunPlugin(%s)" % self.url(action="fav", id=dev.entity_id, op="add")))
            ctx.append(("Refresh", "Container.Refresh"))
            li.addContextMenuItems(ctx)
            op = "press" if dev.is_controllable or dev.domain == "camera" else "controls"
            xbmcplugin.addDirectoryItem(self.handle, self.url(action=op, id=dev.entity_id), li, isFolder=False)

    def finish(self, title=None, cache=False):
        if title:
            xbmcplugin.setPluginCategory(self.handle, title)
        xbmcplugin.setContent(self.handle, "files")
        xbmcplugin.addSortMethod(self.handle, xbmcplugin.SORT_METHOD_UNSORTED)  # keep our order
        xbmcplugin.endOfDirectory(self.handle, cacheToDisc=cache, updateListing=False)

    def error_listing(self, message):
        self.add_action("[COLOR %s]%s[/COLOR]" % (ALERT_COLOR, message), self.url(action="check"), "alert",
                        plot=message + "\n\nClick to test the connection again.")
        self.add_action("Open settings", self.url(action="settings"), "settings")
        self.add_action("Use the demo home instead", self.url(action="use_demo"), "home")
        self.finish(ADDON_NAME)

    # -- screens ----------------------------------------------------------------
    def do_home(self):
        devs = [d for d in self.devices if visible(d)]
        lights_on = [d for d in devs if d.domain == "light" and d.is_on]
        summary = ["%d light%s on" % (len(lights_on), "" if len(lights_on) == 1 else "s")]
        climate = next((d for d in devs if d.domain == "climate"), None)
        if climate and climate.attributes.get("current_temperature") is not None:
            summary.append("%s inside" % climate.status_text().split(" · ")[0])
        unlocked = [d for d in devs if d.domain == "lock" and d.state == "unlocked"]
        if unlocked:
            summary.append("[COLOR %s]%s unlocked[/COLOR]" % (ALERT_COLOR, ", ".join(d.name for d in unlocked)))
        open_covers = [d for d in devs if d.domain == "binary_sensor" and d.is_on
                       and d.attributes.get("device_class") in ("door", "window", "garage_door", "smoke")]
        for d in open_covers:
            summary.append("[COLOR %s]%s %s[/COLOR]" % (ALERT_COLOR, d.name, d.status_text().lower()))

        self.add_action("[B]%s[/B]   %s" % (self.backend.name, "  ·  ".join(summary)), self.url(action="check"),
                        "home", plot="Click to check the connection.")
        self.add_action("Ask Home Hub…", self.url(action="command"), "command",
                        plot="Type or dictate a command, e.g.\n“turn off the kitchen lights”\n“dim the floor lamp "
                             "to 30%”\n“set the thermostat to 21”\n“movie night”")
        if load_favorites():
            self.add_folder("Favourites", self.url(action="favorites"), "favorites")
        if self.backend.areas():
            self.add_folder("Rooms", self.url(action="rooms"), "room")
        if any(d.is_routine for d in devs):
            self.add_folder("Routines & scenes", self.url(action="routines"), "routine")
        for domain, label in DOMAINS:
            items = [d for d in devs if d.domain == domain]
            if not items:
                continue
            on = sum(1 for d in items if d.is_on)
            extra = "  [COLOR %s](%d on)[/COLOR]" % (ON_COLOR, on) if on and domain not in READ_ONLY_DOMAINS else ""
            self.add_folder("%s%s" % (label, extra), self.url(action="type", domain=domain),
                            domain + ("_on" if on else "_off"))
        if lights_on:
            self.add_action("Turn off all lights", self.url(action="all_off"), "power",
                            plot="Turns off %s." % ", ".join(d.name for d in lights_on))
        self.add_action("Settings", self.url(action="settings"), "settings")
        self.finish()

    def do_favorites(self):
        favs = load_favorites()
        by_id = {d.entity_id: d for d in self.devices}
        self.add_devices([by_id[f] for f in favs if f in by_id])
        self.finish("Favourites")

    def do_rooms(self):
        by_id = {d.entity_id: d for d in self.devices}
        for area in sorted(self.backend.areas(), key=lambda a: a.name.lower()):
            devs = [by_id[e] for e in area.entity_ids if e in by_id and visible(by_id[e])]
            if not devs:
                continue
            on = [d for d in devs if d.domain == "light" and d.is_on]
            temps = [d for d in devs if d.domain == "climate" or
                     (d.domain == "sensor" and d.attributes.get("device_class") == "temperature")]
            info = ["%d device%s" % (len(devs), "" if len(devs) == 1 else "s")]
            if on:
                info.append("[COLOR %s]%d light%s on[/COLOR]" % (ON_COLOR, len(on), "" if len(on) == 1 else "s"))
            if temps:
                info.append(temps[0].status_text().split(" · ")[0])
            self.add_folder("%s   [COLOR %s]%s[/COLOR]" % (area.name, OFF_COLOR, " · ".join(info)),
                            self.url(action="room", name=area.name), "room",
                            plot="\n".join(d.name + ": " + d.status_text() for d in devs))
        unassigned = [d for d in self.devices if visible(d) and not d.area and not d.is_routine]
        if unassigned:
            self.add_folder("Other devices", self.url(action="room", name=""), "device_off")
        self.finish("Rooms")

    def do_room(self):
        name = self.params.get("name", "")
        devs = [d for d in self.devices if visible(d) and not d.is_routine and (d.area or "") == name]
        order = {dom: i for i, (dom, _) in enumerate(DOMAINS)}
        devs.sort(key=lambda d: (order.get(d.domain, 99), d.name.lower()))
        lights_on = [d for d in devs if d.domain == "light" and d.is_on]
        if name and lights_on:
            self.add_action("Turn off %s lights" % name, self.url(action="all_off", area=name), "power")
        elif name and any(d.domain == "light" for d in devs):
            self.add_action("Turn on %s lights" % name, self.url(action="room_on", area=name), "light_on")
        self.add_devices(devs, show_area=False)
        self.finish(name or "Other devices")

    def do_type(self):
        domain = self.params["domain"]
        self.add_devices([d for d in self.devices if d.domain == domain and visible(d)])
        self.finish(DOMAIN_NAMES.get(domain, domain))

    def do_routines(self):
        self.add_devices([d for d in self.devices if d.is_routine and visible(d)], show_area=False)
        self.finish("Routines & scenes")

    # -- actions ------------------------------------------------------------------
    def refresh(self, message=None):
        if message and ADDON.getSettingBool("notify_actions"):
            notify(message)
        xbmc.executebuiltin("Container.Refresh")

    def do_press(self):
        dev = self.device(self.params["id"])
        if dev.domain == "camera":
            return self.show_camera(dev)
        if dev.domain == "lock" and not dev.is_on and ADDON.getSettingBool("confirm_unlock"):
            if not xbmcgui.Dialog().yesno(ADDON_NAME, "Unlock %s?" % dev.name):
                return
        self.refresh(actions.primary_action(self.backend, dev))

    def show_camera(self, dev):
        url = self.backend.image_url(dev)
        if not url:
            notify("No snapshot available for %s" % dev.name, error=True)
            return
        xbmc.executebuiltin("ShowPicture(%s)" % url)

    def do_controls(self):
        dev = self.device(self.params["id"])
        d, a = dev.domain, dev.attributes
        options = []  # (label, callable)
        if dev.primary_action_label():
            options.append((dev.primary_action_label(), lambda: actions.primary_action(self.backend, dev)))
        if d == "light":
            options.append(("Brightness…", lambda: self.pick_percent(
                "Brightness", dev.brightness_pct, lambda v: actions.set_brightness(self.backend, dev, v))))
            modes = a.get("supported_color_modes") or []
            if any(m in modes for m in ("hs", "rgb", "rgbw", "rgbww", "xy", "color_temp")):
                options.append(("Colour…", lambda: self.pick_color(dev)))
        elif d == "fan":
            options.append(("Speed…", lambda: self.pick_percent(
                "Speed", a.get("percentage"), lambda v: actions.set_fan_speed(self.backend, dev, v))))
        elif d == "climate":
            options.append(("Target temperature…", lambda: self.pick_temperature(dev)))
            modes = a.get("hvac_modes") or []
            if modes:
                options.append(("Mode…", lambda: self.pick_from(
                    "Mode", modes, dev.state, lambda m: actions.set_hvac_mode(self.backend, dev, m))))
        elif d == "cover":
            options.append(("Stop", lambda: (self.backend.call("cover", "stop_cover", dev.entity_id),
                                             "%s stopped" % dev.name)[1]))
            options.append(("Position…", lambda: self.pick_percent(
                "Position (100% = open)", a.get("current_position"),
                lambda v: actions.set_cover_position(self.backend, dev, v))))
        elif d == "media_player":
            options.append(("Volume…", lambda: self.pick_percent(
                "Volume", int(round(float(a.get("volume_level") or 0) * 100)),
                lambda v: actions.set_volume(self.backend, dev, v))))
            if dev.is_on:
                options.append(("Turn off", lambda: (self.backend.call(d, "turn_off", dev.entity_id),
                                                     "%s off" % dev.name)[1]))
        elif d == "camera":
            options = [("Show snapshot", lambda: self.show_camera(dev))]
        if d in READ_ONLY_DOMAINS or not options:
            details = ["%s: %s" % (dev.name, dev.status_text())]
            details += ["%s: %s" % (k.replace("_", " ").title(), v) for k, v in sorted(a.items())
                        if k not in ("friendly_name", "icon", "entity_picture") and v not in (None, "", [])]
            xbmcgui.Dialog().textviewer(dev.name, "\n".join(details))
            return
        choice = xbmcgui.Dialog().select("%s — %s" % (dev.name, dev.status_text()), [o[0] for o in options])
        if choice < 0:
            return
        message = options[choice][1]()
        if message:
            self.refresh(message)

    def pick_percent(self, title, current, apply):
        levels = list(range(100, -1, -10))
        labels = ["%d%%%s" % (v, "  (now)" if current is not None and abs(v - current) < 5 else "") for v in levels]
        labels.append("Exact value…")
        choice = xbmcgui.Dialog().select(title, labels,
                                         preselect=next((i for i, v in enumerate(levels)
                                                         if current is not None and abs(v - current) < 5), 0))
        if choice < 0:
            return None
        if choice == len(levels):
            value = xbmcgui.Dialog().numeric(0, title + " (0-100)", str(current or ""))
            if not value:
                return None
            return apply(int(value))
        return apply(levels[choice])

    def pick_temperature(self, dev):
        a = dev.attributes
        lo, hi = float(a.get("min_temp", 7)), float(a.get("max_temp", 35))
        step = float(a.get("target_temp_step") or (1 if a.get("temperature_unit") == "°F" else 0.5))
        current = a.get("temperature")
        values, v = [], hi
        while v >= lo - 1e-6:
            values.append(round(v, 1))
            v -= step
        labels = ["%g%s%s" % (t, a.get("temperature_unit", "°"),
                              "  (now)" if current is not None and abs(t - float(current)) < step / 2 else "")
                  for t in values]
        pre = next((i for i, t in enumerate(values) if current is not None and abs(t - float(current)) < step / 2), 0)
        choice = xbmcgui.Dialog().select("%s target" % dev.name, labels, preselect=pre)
        if choice < 0:
            return None
        return actions.set_temperature(self.backend, dev, values[choice])

    def pick_color(self, dev):
        names = [c[0] for c in actions.COLORS]
        choice = xbmcgui.Dialog().select("%s colour" % dev.name, names)
        return actions.set_color(self.backend, dev, names[choice]) if choice >= 0 else None

    def pick_from(self, title, values, current, apply):
        labels = [v.replace("_", " ").title() + ("  (now)" if v == current else "") for v in values]
        choice = xbmcgui.Dialog().select(title, labels,
                                         preselect=values.index(current) if current in values else 0)
        return apply(values[choice]) if choice >= 0 else None

    def do_fav(self):
        favs = load_favorites()
        eid = self.params["id"]
        if self.params.get("op") == "del":
            favs = [f for f in favs if f != eid]
            message = "Unpinned"
        else:
            if eid not in favs:
                favs.append(eid)
            message = "Pinned to Favourites"
        save_favorites(favs)
        notify(message)
        xbmc.executebuiltin("Container.Refresh")

    def do_all_off(self):
        area = self.params.get("area")
        n = actions.turn_off_domain(self.backend, self.devices, "light", area)
        self.refresh("Turned off %d light%s" % (n, "" if n == 1 else "s"))

    def do_room_on(self):
        area = self.params["area"]
        ids = [d.entity_id for d in self.devices if d.domain == "light" and d.area == area and d.available]
        if ids:
            self.backend.call("light", "turn_on", ids)
        self.refresh("%s lights on" % area)

    def do_command(self):
        text = self.params.get("text")
        if not text:
            kb = xbmc.Keyboard("", "Ask Home Hub  (e.g. “turn off the kitchen lights”)")
            kb.doModal()
            if not kb.isConfirmed() or not kb.getText().strip():
                return
            text = kb.getText()
        result = commands.run(text, self.backend, self.devices, self.backend.areas())
        notify(result.message, error=not result.ok)
        xbmc.executebuiltin("Container.Refresh")

    def do_check(self):
        try:
            message = self.backend.check()
        except BackendError as e:
            xbmcgui.Dialog().ok(ADDON_NAME, str(e))
            return
        xbmcgui.Dialog().ok(ADDON_NAME, message)
        xbmc.executebuiltin("Container.Refresh")

    def do_settings(self):
        ADDON.openSettings()
        xbmc.executebuiltin("Container.Refresh")

    def do_use_demo(self):
        ADDON.setSettingInt("backend", 0)
        xbmc.executebuiltin("Container.Refresh")

    def do_reset_demo(self):
        from .backends.demo import DemoBackend
        if xbmcgui.Dialog().yesno(ADDON_NAME, "Reset the demo home to its starting state?"):
            DemoBackend(os.path.join(PROFILE, "demo_home.json")).reset()
            notify("Demo home reset")

    def do_pick_cinema_room(self):
        areas = sorted(a.name for a in self.backend.areas())
        labels = ["Every light in the house"] + areas
        choice = xbmcgui.Dialog().select("Cinema mode: lights to dim", labels)
        if choice < 0:
            return
        ADDON.setSettingString("cinema_area", "" if choice == 0 else areas[choice - 1])


def run(argv=None):
    Plugin(argv or sys.argv).run()


# Keep the model importable for anyone scripting against the add-on.
__all__ = ["run", "Plugin", "Device"]
