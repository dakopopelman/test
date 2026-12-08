"""Device model shared by every backend.

Entities follow Home Assistant's shape (entity_id / state / attributes) so the
same code drives both the real Home Assistant backend and the demo home.
"""

# Domains we know how to show, in the order they appear on the home screen.
DOMAINS = [
    ("light", "Lights"),
    ("switch", "Plugs & switches"),
    ("fan", "Fans"),
    ("climate", "Climate"),
    ("cover", "Blinds & doors"),
    ("lock", "Locks"),
    ("media_player", "Media"),
    ("vacuum", "Vacuums"),
    ("camera", "Cameras"),
    ("input_boolean", "Toggles"),
    ("sensor", "Sensors"),
    ("binary_sensor", "Detectors"),
]
DOMAIN_NAMES = dict(DOMAINS)

ROUTINE_DOMAINS = ("scene", "script")
TOGGLE_DOMAINS = ("light", "switch", "fan", "input_boolean", "automation")
READ_ONLY_DOMAINS = ("sensor", "binary_sensor")


class Device(object):
    def __init__(self, entity_id, state="unknown", attributes=None, area=None):
        self.entity_id = entity_id
        self.domain = entity_id.split(".", 1)[0]
        self.state = state
        self.attributes = dict(attributes or {})
        self.area = area  # area name or None

    @classmethod
    def from_state(cls, data, area=None):
        return cls(data["entity_id"], data.get("state", "unknown"),
                   data.get("attributes"), area)

    # -- basic properties ----------------------------------------------------
    @property
    def name(self):
        return self.attributes.get("friendly_name") or \
            self.entity_id.split(".", 1)[1].replace("_", " ").title()

    @property
    def available(self):
        return self.state not in ("unavailable", "unknown")

    @property
    def is_on(self):
        if self.domain == "cover":
            return self.state in ("open", "opening")
        if self.domain == "lock":
            return self.state == "unlocked"
        if self.domain == "climate":
            return self.state not in ("off", "unavailable", "unknown")
        if self.domain == "media_player":
            return self.state in ("on", "playing", "paused", "idle", "buffering")
        if self.domain == "vacuum":
            return self.state == "cleaning"
        return self.state == "on"

    @property
    def brightness_pct(self):
        b = self.attributes.get("brightness")
        if b is None or not self.is_on:
            return None
        return int(round(float(b) * 100 / 255))

    @property
    def is_routine(self):
        return self.domain in ROUTINE_DOMAINS

    @property
    def is_controllable(self):
        return self.domain not in READ_ONLY_DOMAINS and self.available

    # -- presentation --------------------------------------------------------
    def status_text(self):
        a = self.attributes
        if not self.available:
            return "Offline"
        d = self.domain
        if d == "light":
            if not self.is_on:
                return "Off"
            pct = self.brightness_pct
            return "On" if pct is None else "%d%%" % pct
        if d == "fan":
            if not self.is_on:
                return "Off"
            pct = a.get("percentage")
            return "On" if pct is None else "On · %d%%" % pct
        if d == "climate":
            unit = a.get("temperature_unit", "°")
            cur = a.get("current_temperature")
            target = a.get("temperature")
            parts = []
            if cur is not None:
                parts.append("%s%s" % (_num(cur), unit))
            if self.state == "off":
                parts.append("Off")
            else:
                parts.append(self.state.replace("_", " ").title())
                if target is not None:
                    parts.append("→ %s%s" % (_num(target), unit))
            return " · ".join(parts)
        if d == "cover":
            pos = a.get("current_position")
            label = self.state.title()
            if pos is not None and self.state == "open" and pos < 100:
                label = "%d%% open" % pos
            return label
        if d == "lock":
            return self.state.title()
        if d == "media_player":
            title = a.get("media_title")
            label = self.state.title()
            if title and self.state in ("playing", "paused"):
                label += " · %s" % title
            return label
        if d in ("sensor",):
            unit = a.get("unit_of_measurement", "")
            sep = "" if unit.startswith("°") or unit == "%" else " "
            return ("%s%s%s" % (_num(self.state), sep, unit)).strip()
        if d == "binary_sensor":
            return _binary_label(a.get("device_class"), self.state == "on")
        if d in ("scene", "script"):
            return "Routine"
        return self.state.replace("_", " ").title()

    def primary_action_label(self):
        d = self.domain
        if d in ROUTINE_DOMAINS:
            return "Run"
        if d == "cover":
            return "Close" if self.is_on else "Open"
        if d == "lock":
            return "Lock" if self.is_on else "Unlock"
        if d == "camera":
            return "Show snapshot"
        if d in READ_ONLY_DOMAINS:
            return None
        return "Turn off" if self.is_on else "Turn on"

    def __repr__(self):
        return "<Device %s=%s>" % (self.entity_id, self.state)


class Area(object):
    def __init__(self, area_id, name, entity_ids):
        self.area_id = area_id
        self.name = name
        self.entity_ids = list(entity_ids)

    def __repr__(self):
        return "<Area %s (%d)>" % (self.name, len(self.entity_ids))


def _num(value):
    try:
        f = float(value)
    except (TypeError, ValueError):
        return str(value)
    return ("%d" % f) if f == int(f) else ("%.1f" % f)


_BINARY_LABELS = {
    "door": ("Open", "Closed"),
    "window": ("Open", "Closed"),
    "garage_door": ("Open", "Closed"),
    "opening": ("Open", "Closed"),
    "motion": ("Motion", "Clear"),
    "occupancy": ("Occupied", "Clear"),
    "presence": ("Home", "Away"),
    "smoke": ("SMOKE!", "Clear"),
    "moisture": ("Wet", "Dry"),
    "battery": ("Low", "Normal"),
}


def _binary_label(device_class, on):
    on_label, off_label = _BINARY_LABELS.get(device_class, ("On", "Off"))
    return on_label if on else off_label
