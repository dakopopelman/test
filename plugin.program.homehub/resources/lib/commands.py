"""A small English command parser, the add-on's answer to "Hey ..., turn off the lights".

Kodi has no microphone API, but on-screen keyboards on Android TV / phones
(Kore, Yatse) offer voice dictation, so typed or spoken text both land here.

Examples understood:
    turn off the kitchen light          lights off
    turn on living room                 switch everything off in the bedroom
    dim the floor lamp to 30%           set bedroom light to 70 percent
    set the thermostat to 21            make the bedside lamp blue
    open the blinds / close curtains    lock the front door
    movie night / run good night        what's the temperature in the kitchen
"""
import difflib
import re

from . import actions

_FILLER = re.compile(r"\b(the|my|please|all of|in|on the|at|a)\b", re.I)
_NUMBER = re.compile(r"(-?\d+(?:[.,]\d+)?)\s*(%|percent|degrees?|°)?")


class CommandResult(object):
    def __init__(self, ok, message):
        self.ok = ok
        self.message = message

    def __repr__(self):
        return "<CommandResult %s %r>" % (self.ok, self.message)


def _norm(text):
    text = text.lower().strip().rstrip(".!?")
    text = re.sub(r"^(hey|ok|okay)\s+\w+[,\s]+", "", text)  # "hey home, ..."
    text = text.replace("'", "").replace(",", " ")
    return re.sub(r"\s+", " ", text)


def _clean(text):
    return re.sub(r"\s+", " ", _FILLER.sub(" ", text)).strip()


class Resolver(object):
    def __init__(self, devices, areas):
        self.devices = [d for d in devices if d.available]
        self.area_names = sorted({a.name for a in areas} | {d.area for d in devices if d.area},
                                 key=len, reverse=True)

    def find_area(self, text):
        for name in self.area_names:
            if re.search(r"\b%s\b" % re.escape(name.lower()), text):
                return name
        return None

    def match(self, text, domains=None, area=None):
        """Best device for a free-text target, or None."""
        pool = [d for d in self.devices
                if (domains is None or d.domain in domains) and (area is None or d.area == area)]
        if not pool:
            return None
        text = _clean(text)
        if not text:
            return pool[0] if len(pool) == 1 else None

        def score(d):
            name = d.name.lower()
            full = ("%s %s" % (d.area or "", name)).lower()
            if text in (name, full):
                return 2.0
            if text in full or name in text:
                return 1.5 + len(name) / 100.0
            words = set(text.split())
            overlap = len(words & set(full.split())) / float(len(words))
            return max(overlap, difflib.SequenceMatcher(None, text, name).ratio())

        best = max(pool, key=score)
        return best if score(best) >= 0.6 else None


def run(text, backend, devices, areas):
    """Parse `text` and perform it on `backend`. Returns a CommandResult."""
    cmd = _norm(text)
    if not cmd:
        return CommandResult(False, "Say something like “turn off the kitchen light”.")
    r = Resolver(devices, areas)
    try:
        return _dispatch(cmd, r, backend, devices) or CommandResult(
            False, "Sorry, I didn't understand “%s”." % text.strip())
    except Exception as e:  # backend errors surface as a friendly message
        return CommandResult(False, str(e))


def _dispatch(cmd, r, backend, devices):
    # Questions: "what's the temperature in the kitchen", "is the front door locked"
    if re.match(r"^(what|whats|which|how|is|are)\b", cmd):
        return _answer(cmd, r)

    # Routines: "movie night", "run good night", "activate leaving home"
    routine_text = re.sub(r"^(run|start|activate|set scene|scene|routine)\s+", "", cmd)
    routine = r.match(routine_text, domains=("scene", "script"))
    if routine and (routine_text != cmd or _clean(routine_text) == routine.name.lower()):
        return CommandResult(True, actions.primary_action(backend, routine))

    # Colours: "make the bedside lamp blue", "set kitchen light to red"
    for name, _ in actions.COLORS:
        if re.search(r"\b%s$" % name.lower(), cmd):
            target = re.sub(r"^(make|set|turn|change|color|colour)\s+", "", cmd[: -len(name)])
            target = re.sub(r"\b(to|into)\s*$", "", target)
            dev = r.match(target, domains=("light",))
            if dev:
                return CommandResult(True, actions.set_color(backend, dev, name))

    # On / off, single device or whole room / domain.
    m = re.match(r"^(?:turn|switch|shut|power)\s+(on|off)\s+(.*)$", cmd) or \
        re.match(r"^(?:turn|switch|shut|power)\s+(.*?)\s+(on|off)$", cmd) or \
        re.match(r"^(.*?)\s+(on|off)$", cmd)
    if m:
        a, b = m.groups()
        on_off, target = (a, b) if a in ("on", "off") else (b, a)
        return _on_off(on_off == "on", target, r, backend, devices)

    # Numbers: brightness, temperature, position, volume.
    m = re.match(r"^(?:set|dim|brighten|change|turn|make|put)?\s*(.*?)\s+(?:to|at)\s+(.+)$", cmd)
    if m:
        target, value = m.groups()
        num = _NUMBER.search(value)
        if num:
            return _set_value(target, float(num.group(1).replace(",", ".")), num.group(2), r, backend)

    m = re.match(r"^(open|close|raise|lower)\s+(.*)$", cmd)
    if m:
        dev = r.match(m.group(2), domains=("cover",), area=r.find_area(m.group(2)) if not
                      r.match(m.group(2), domains=("cover",)) else None)
        if dev:
            service = "open_cover" if m.group(1) in ("open", "raise") else "close_cover"
            backend.call("cover", service, dev.entity_id)
            return CommandResult(True, "%s %s" % (dev.name, "opening" if service == "open_cover" else "closing"))

    m = re.match(r"^(lock|unlock)\s+(.*)$", cmd)
    if m:
        dev = r.match(m.group(2), domains=("lock",))
        if dev:
            backend.call("lock", m.group(1), dev.entity_id)
            return CommandResult(True, "%s %sed" % (dev.name, m.group(1)))

    if routine:  # last resort: a fuzzy routine name
        return CommandResult(True, actions.primary_action(backend, routine))
    return None


_GROUP_WORDS = {"lights": "light", "lamps": "light", "plugs": "switch", "switches": "switch",
                "fans": "fan", "blinds": "cover", "curtains": "cover", "shades": "cover",
                "tvs": "media_player", "speakers": "media_player"}
_GROUP_LABELS = {"light": "lights", "switch": "plugs", "fan": "fans", "cover": "blinds",
                 "media_player": "TVs & speakers"}
_SINGLE_DOMAINS = ("light", "switch", "fan", "input_boolean", "media_player", "climate",
                   "automation", "vacuum")


def _on_off(on, target, r, backend, devices):
    area = r.find_area(target)
    rest = _clean(re.sub(re.escape(area.lower()), " ", target) if area else target)
    rest = re.sub(r"^(all|every|everything in)\s+", "", rest).strip()

    domains = None
    if rest in _GROUP_WORDS:                       # "lights off", "kitchen lights on"
        domains = (_GROUP_WORDS[rest],)
    elif rest in ("", "everything", "all", "every thing", "stuff"):
        if not area and not rest:
            return None
        # "turn on the kitchen" -> its lights; "everything off" -> all powered things
        domains = ("light",) if on else ("light", "switch", "fan", "media_player")
    else:
        dev = r.match(target, domains=_SINGLE_DOMAINS)
        if dev is None and area and rest in ("light", "lamp"):
            domains = ("light",)
        elif dev is None:
            return None
        else:
            if dev.is_on == on:
                return CommandResult(True, "%s is already %s" % (dev.name, "on" if on else "off"))
            return CommandResult(True, actions.primary_action(backend, dev))

    targets = [d for d in r.devices if d.domain in domains and d.is_on != on
               and (area is None or d.area == area)]
    for dom in domains:
        ids = [d.entity_id for d in targets if d.domain == dom]
        if not ids:
            continue
        if dom == "cover":
            backend.call(dom, "open_cover" if on else "close_cover", ids)
        else:
            backend.call(dom, "turn_on" if on else "turn_off", ids)
    what = _GROUP_LABELS.get(domains[0], "devices") if len(domains) == 1 else "devices"
    where = " in the %s" % area if area else ""
    if not targets:
        return CommandResult(True, "All %s%s are already %s" % (what, where, "on" if on else "off"))
    if len(targets) == 1:
        what = {"lights": "light", "plugs": "plug", "fans": "fan", "devices": "device"}.get(what, what)
    return CommandResult(True, "Turned %s %d %s%s" % ("on" if on else "off", len(targets), what, where))


def _set_value(target, value, unit, r, backend):
    unit = (unit or "").strip()
    percent = unit in ("%", "percent")
    degrees = unit.startswith("degree") or unit == "°"
    for word, domains in (("volume", ("media_player",)), ("speed", ("fan",))):
        if word in target:
            dev = r.match(target.replace(word, ""), domains=domains)
            if dev:
                fn = actions.set_volume if word == "volume" else actions.set_fan_speed
                return CommandResult(True, fn(backend, dev, value))
    if degrees or re.search(r"thermostat|heat|temperature|ac\b|air", target):
        dev = r.match(target, domains=("climate",)) or (r.match("", domains=("climate",)))
        if dev:
            return CommandResult(True, actions.set_temperature(backend, dev, value))
    order = [("light", actions.set_brightness), ("cover", actions.set_cover_position),
             ("fan", actions.set_fan_speed), ("climate", actions.set_temperature),
             ("media_player", actions.set_volume)]
    if not percent:
        order.insert(0, order.pop(3))  # bare numbers lean towards a thermostat
    for domain, fn in order:
        dev = r.match(target, domains=(domain,))
        if dev:
            return CommandResult(True, fn(backend, dev, value))
    return None


def _answer(cmd, r):
    area = r.find_area(cmd)
    if "temperature" in cmd or "warm" in cmd or "cold" in cmd or "hot" in cmd:
        pool = [d for d in r.devices if (d.domain == "sensor" and d.attributes.get("device_class") == "temperature")
                or d.domain == "climate"]
        if area:
            pool = [d for d in pool if d.area == area] or pool
        if "outside" in cmd or "outdoor" in cmd:
            pool = [d for d in pool if "outdoor" in d.name.lower() or (d.area or "").lower() == "outside"] or pool
        if pool:
            return CommandResult(True, "; ".join("%s: %s" % (d.name, d.status_text()) for d in pool[:4]))
    if re.search(r"lights? (on|are on)|which lights", cmd):
        on = [d.name for d in r.devices if d.domain == "light" and d.is_on and (area is None or d.area == area)]
        return CommandResult(True, ("Lights on: " + ", ".join(on)) if on else "All lights are off")
    target = re.sub(r"^(what|whats|how|is|are)\s+(is\s+)?", "", cmd)
    target = re.sub(r"\s+(locked|open|closed|on|off|status)$", "", target)
    dev = r.match(target)
    if dev:
        return CommandResult(True, "%s: %s" % (dev.name, dev.status_text()))
    return None
