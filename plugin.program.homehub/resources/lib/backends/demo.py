"""A simulated home so the add-on can be tried without any smart-home hub.

State is saved to a JSON file in the add-on profile, so toggles survive between
plugin invocations (Kodi starts a fresh Python run for every click).
"""
import copy
import json
import os

from ..devices import Area, Device
from . import BackendError


def _light(name, on=False, brightness=255, color=True):
    attrs = {"friendly_name": name, "brightness": brightness if on else None,
             "supported_color_modes": ["hs", "color_temp"] if color else ["brightness"]}
    return "on" if on else "off", attrs


SEED_AREAS = [
    ("living_room", "Living Room", {
        "light.living_room_ceiling": _light("Ceiling Light", True, 200),
        "light.living_room_lamp": _light("Floor Lamp", True, 120),
        "media_player.living_room_tv": ("playing", {"friendly_name": "Living Room TV", "volume_level": 0.3,
                                                    "media_title": "Kodi"}),
        "climate.living_room": ("heat", {"friendly_name": "Thermostat", "current_temperature": 20.5,
                                         "temperature": 21.5, "min_temp": 7, "max_temp": 30,
                                         "temperature_unit": "°C",
                                         "hvac_modes": ["off", "heat", "cool", "auto"]}),
        "cover.living_room_blinds": ("open", {"friendly_name": "Blinds", "current_position": 100}),
    }),
    ("kitchen", "Kitchen", {
        "light.kitchen": _light("Kitchen Light", False, 255, color=False),
        "switch.coffee_maker": ("off", {"friendly_name": "Coffee Maker"}),
        "sensor.kitchen_temperature": ("22.1", {"friendly_name": "Kitchen Temperature",
                                                "unit_of_measurement": "°C", "device_class": "temperature"}),
    }),
    ("bedroom", "Bedroom", {
        "light.bedroom": _light("Bedroom Light", False),
        "light.bedside": _light("Bedside Lamp", False, 80),
        "fan.bedroom": ("off", {"friendly_name": "Ceiling Fan", "percentage": 0}),
        "cover.bedroom_curtains": ("closed", {"friendly_name": "Curtains", "current_position": 0}),
    }),
    ("entrance", "Entrance", {
        "lock.front_door": ("locked", {"friendly_name": "Front Door"}),
        "binary_sensor.front_door": ("off", {"friendly_name": "Front Door Sensor", "device_class": "door"}),
        "light.porch": _light("Porch Light", False, 255, color=False),
        "binary_sensor.hallway_motion": ("off", {"friendly_name": "Hallway Motion", "device_class": "motion"}),
    }),
    ("outside", "Outside", {
        "sensor.outdoor_temperature": ("8.4", {"friendly_name": "Outdoor Temperature",
                                               "unit_of_measurement": "°C", "device_class": "temperature"}),
        "switch.garden_sprinkler": ("off", {"friendly_name": "Garden Sprinkler"}),
        "vacuum.robot": ("docked", {"friendly_name": "Robot Vacuum", "battery_level": 92}),
    }),
]

SEED_ROUTINES = {
    "scene.movie_night": ("Movie Night", {
        "light.living_room_ceiling": ("off", {}),
        "light.living_room_lamp": ("on", {"brightness": 40}),
        "cover.living_room_blinds": ("closed", {"current_position": 0}),
    }),
    "scene.good_morning": ("Good Morning", {
        "light.kitchen": ("on", {"brightness": 255}),
        "switch.coffee_maker": ("on", {}),
        "cover.bedroom_curtains": ("open", {"current_position": 100}),
        "climate.living_room": ("heat", {"temperature": 21.5}),
    }),
    "scene.good_night": ("Good Night", {
        "light.living_room_ceiling": ("off", {}), "light.living_room_lamp": ("off", {}),
        "light.kitchen": ("off", {}), "light.bedroom": ("off", {}),
        "light.bedside": ("on", {"brightness": 25}), "light.porch": ("off", {}),
        "lock.front_door": ("locked", {}), "media_player.living_room_tv": ("off", {}),
        "cover.living_room_blinds": ("closed", {"current_position": 0}),
        "climate.living_room": ("heat", {"temperature": 18}),
    }),
    "script.leaving_home": ("Leaving Home", {
        "light.living_room_ceiling": ("off", {}), "light.living_room_lamp": ("off", {}),
        "light.kitchen": ("off", {}), "light.bedroom": ("off", {}), "light.bedside": ("off", {}),
        "switch.coffee_maker": ("off", {}), "lock.front_door": ("locked", {}),
        "media_player.living_room_tv": ("off", {}), "climate.living_room": ("heat", {"temperature": 16}),
    }),
}


def _seed():
    entities, areas = {}, []
    for area_id, area_name, devs in SEED_AREAS:
        areas.append({"id": area_id, "name": area_name, "entities": list(devs)})
        for eid, (state, attrs) in devs.items():
            entities[eid] = {"state": state, "attributes": copy.deepcopy(attrs)}
    scenes = {}
    for eid, (name, targets) in SEED_ROUTINES.items():
        entities[eid] = {"state": "scening", "attributes": {"friendly_name": name}}
        scenes[eid] = {k: {"state": s, "attributes": a} for k, (s, a) in targets.items()}
    return {"entities": entities, "areas": areas, "scenes": scenes}


class DemoBackend(object):
    name = "Demo home"

    def __init__(self, state_file=None):
        self.state_file = state_file
        self.data = None
        if state_file and os.path.exists(state_file):
            try:
                with open(state_file) as f:
                    self.data = json.load(f)
            except (OSError, ValueError):
                self.data = None
        if not self.data:
            self.data = _seed()

    def _save(self):
        if not self.state_file:
            return
        d = os.path.dirname(self.state_file)
        if d and not os.path.isdir(d):
            os.makedirs(d)
        with open(self.state_file, "w") as f:
            json.dump(self.data, f)

    def reset(self):
        self.data = _seed()
        self._save()

    # -- backend interface -----------------------------------------------------
    def check(self):
        return "Demo home with %d devices (no hub needed)" % len(self.data["entities"])

    def areas(self):
        return [Area(a["id"], a["name"], a["entities"]) for a in self.data["areas"]]

    def devices(self):
        area_of = {}
        for a in self.data["areas"]:
            for eid in a["entities"]:
                area_of[eid] = a["name"]
        return [Device(eid, e["state"], e["attributes"], area_of.get(eid))
                for eid, e in self.data["entities"].items()]

    def image_url(self, device):
        return None

    def call(self, domain, service, entity_ids=None, **data):
        if domain == "scene" and service == "create":
            self._create_scene(data["scene_id"], data.get("snapshot_entities", []))
            self._save()
            return
        if entity_ids is None:
            entity_ids = []
        if isinstance(entity_ids, str):
            entity_ids = [entity_ids]
        if entity_ids == ["all"]:
            entity_ids = [e for e in self.data["entities"] if e.startswith(domain + ".")]
        for eid in entity_ids:
            if eid not in self.data["entities"]:
                raise BackendError("Unknown device %s" % eid)
            self._apply(domain, service, eid, data)
        self._save()

    # -- simulation ------------------------------------------------------------
    def _create_scene(self, scene_id, snapshot):
        eid = "scene." + scene_id
        self.data["scenes"][eid] = {
            e: copy.deepcopy(self.data["entities"][e]) for e in snapshot if e in self.data["entities"]}
        self.data["entities"].setdefault(eid, {"state": "scening", "attributes": {"friendly_name": scene_id}})

    def _apply(self, domain, service, eid, data):
        ent = self.data["entities"][eid]
        attrs = ent["attributes"]
        kind = eid.split(".", 1)[0]

        if kind in ("scene", "script") and service == "turn_on":
            for target, value in self.data["scenes"].get(eid, {}).items():
                if target in self.data["entities"]:
                    t = self.data["entities"][target]
                    t["state"] = value["state"]
                    t["attributes"].update(value["attributes"])
            return

        if service == "toggle":
            service = "turn_off" if ent["state"] in ("on", "playing", "paused", "idle", "heat", "cool", "auto") \
                else "turn_on"

        if service == "turn_on":
            if kind == "climate":
                ent["state"] = attrs.get("hvac_modes", ["heat"])[1] if ent["state"] == "off" else ent["state"]
            elif kind == "media_player":
                ent["state"] = "idle"
            else:
                ent["state"] = "on"
            if kind == "light":
                if "brightness_pct" in data:
                    attrs["brightness"] = int(round(data["brightness_pct"] * 255 / 100.0))
                    if data["brightness_pct"] == 0:
                        ent["state"] = "off"
                elif not attrs.get("brightness"):
                    attrs["brightness"] = 255
                for k in ("rgb_color", "color_temp_kelvin"):
                    if k in data:
                        attrs[k] = data[k]
            if kind == "fan" and not attrs.get("percentage"):
                attrs["percentage"] = 50
        elif service == "turn_off":
            ent["state"] = "off"
            if kind == "light":
                attrs["brightness"] = None
            if kind == "fan":
                attrs["percentage"] = 0
        elif service == "set_percentage":
            attrs["percentage"] = int(data["percentage"])
            ent["state"] = "on" if attrs["percentage"] > 0 else "off"
        elif service == "set_temperature":
            attrs["temperature"] = float(data["temperature"])
            if ent["state"] == "off":
                ent["state"] = "heat"
        elif service == "set_hvac_mode":
            ent["state"] = data["hvac_mode"]
        elif service == "open_cover":
            ent["state"], attrs["current_position"] = "open", 100
        elif service == "close_cover":
            ent["state"], attrs["current_position"] = "closed", 0
        elif service == "stop_cover":
            pass
        elif service == "set_cover_position":
            attrs["current_position"] = int(data["position"])
            ent["state"] = "open" if attrs["current_position"] > 0 else "closed"
        elif service == "lock":
            ent["state"] = "locked"
        elif service == "unlock":
            ent["state"] = "unlocked"
        elif service == "media_play_pause":
            ent["state"] = "paused" if ent["state"] == "playing" else "playing"
        elif service == "volume_set":
            attrs["volume_level"] = float(data["volume_level"])
        elif service == "start":
            ent["state"] = "cleaning"
        elif service == "return_to_base":
            ent["state"] = "returning"
        else:
            raise BackendError("Demo home does not support %s.%s" % (domain, service))
