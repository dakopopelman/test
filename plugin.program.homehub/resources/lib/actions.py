"""Device actions, independent of Kodi so they can be unit tested."""

COLORS = [
    ("Warm white", {"color_temp_kelvin": 2700}),
    ("Neutral white", {"color_temp_kelvin": 4000}),
    ("Daylight", {"color_temp_kelvin": 6000}),
    ("Red", {"rgb_color": [255, 0, 0]}),
    ("Orange", {"rgb_color": [255, 128, 0]}),
    ("Yellow", {"rgb_color": [255, 220, 0]}),
    ("Green", {"rgb_color": [0, 255, 0]}),
    ("Cyan", {"rgb_color": [0, 255, 255]}),
    ("Blue", {"rgb_color": [0, 0, 255]}),
    ("Purple", {"rgb_color": [160, 32, 240]}),
    ("Pink", {"rgb_color": [255, 105, 180]}),
]

CINEMA_SCENE_ID = "homehub_before_playback"


def primary_action(backend, dev):
    """What a click on a device tile does. Returns a short status message."""
    d, eid = dev.domain, dev.entity_id
    if d in ("scene", "script"):
        backend.call(d, "turn_on", eid)
        return "%s started" % dev.name
    if d == "cover":
        backend.call("cover", "close_cover" if dev.is_on else "open_cover", eid)
        return "%s %s" % (dev.name, "closing" if dev.is_on else "opening")
    if d == "lock":
        backend.call("lock", "lock" if dev.is_on else "unlock", eid)
        return "%s %s" % (dev.name, "locked" if dev.is_on else "unlocked")
    if d == "media_player":
        if dev.state in ("playing", "paused"):
            backend.call(d, "media_play_pause", eid)
            return "%s %s" % (dev.name, "paused" if dev.state == "playing" else "playing")
        backend.call(d, "turn_off" if dev.is_on else "turn_on", eid)
    elif d == "vacuum":
        backend.call(d, "return_to_base" if dev.is_on else "start", eid)
        return "%s %s" % (dev.name, "returning to dock" if dev.is_on else "started cleaning")
    elif d == "climate":
        backend.call(d, "turn_off" if dev.is_on else "turn_on", eid)
    elif d == "automation":
        backend.call(d, "toggle", eid)
    else:
        backend.call(d, "turn_off" if dev.is_on else "turn_on", eid)
    return "%s turned %s" % (dev.name, "off" if dev.is_on else "on")


def set_brightness(backend, dev, pct):
    pct = max(0, min(100, int(pct)))
    if pct == 0:
        backend.call("light", "turn_off", dev.entity_id)
        return "%s off" % dev.name
    backend.call("light", "turn_on", dev.entity_id, brightness_pct=pct)
    return "%s at %d%%" % (dev.name, pct)


def set_color(backend, dev, color_name):
    for name, data in COLORS:
        if name.lower() == color_name.lower():
            backend.call("light", "turn_on", dev.entity_id, **data)
            return "%s set to %s" % (dev.name, name.lower())
    raise ValueError("Unknown colour %s" % color_name)


def set_temperature(backend, dev, temperature):
    backend.call("climate", "set_temperature", dev.entity_id, temperature=float(temperature))
    return "%s set to %s°" % (dev.name, ("%g" % float(temperature)))


def set_hvac_mode(backend, dev, mode):
    backend.call("climate", "set_hvac_mode", dev.entity_id, hvac_mode=mode)
    return "%s mode: %s" % (dev.name, mode)


def set_cover_position(backend, dev, position):
    backend.call("cover", "set_cover_position", dev.entity_id, position=max(0, min(100, int(position))))
    return "%s at %d%%" % (dev.name, int(position))


def set_fan_speed(backend, dev, pct):
    backend.call("fan", "set_percentage", dev.entity_id, percentage=max(0, min(100, int(pct))))
    return "%s at %d%%" % (dev.name, int(pct))


def set_volume(backend, dev, pct):
    backend.call("media_player", "volume_set", dev.entity_id, volume_level=max(0, min(100, int(pct))) / 100.0)
    return "%s volume %d%%" % (dev.name, int(pct))


def turn_off_domain(backend, devices, domain="light", area=None):
    """Turn off every device of a domain that is on (optionally in one area)."""
    targets = [d.entity_id for d in devices
               if d.domain == domain and d.is_on and (area is None or d.area == area)]
    if targets:
        backend.call(domain, "turn_off", targets)
    return len(targets)


# -- cinema mode -----------------------------------------------------------------
def cinema_lights(devices, area=None):
    return [d for d in devices if d.domain == "light" and d.available
            and (not area or (d.area or "").lower() == area.lower())]


def cinema_start(backend, devices, area, level, snapshot=True):
    """Remember the current light state, then dim lights to `level` percent."""
    lights = cinema_lights(devices, area)
    if not lights:
        return 0
    ids = [d.entity_id for d in lights]
    if snapshot:
        backend.call("scene", "create", None, scene_id=CINEMA_SCENE_ID, snapshot_entities=ids)
    dim_lights(backend, lights, level)
    return len(ids)


def dim_lights(backend, lights, level):
    on = [d.entity_id for d in lights if d.is_on or level > 0]
    if not on:
        return
    if level <= 0:
        backend.call("light", "turn_off", on)
    else:
        backend.call("light", "turn_on", on, brightness_pct=int(level))


def cinema_restore(backend):
    backend.call("scene", "turn_on", "scene." + CINEMA_SCENE_ID)
