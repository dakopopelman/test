"""Drives the Kodi plugin screens and the cinema service through stubbed Kodi modules."""
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tests import kodistubs as K  # noqa: E402  (installs the fake Kodi modules)
from resources.lib import plugin, service  # noqa: E402

BASE = "plugin://plugin.program.homehub/"


@pytest.fixture(autouse=True)
def profile(tmp_path, monkeypatch):
    K.reset()
    monkeypatch.setattr(plugin, "PROFILE", str(tmp_path))
    monkeypatch.setattr(plugin, "FAVORITES_FILE", str(tmp_path / "favorites.json"))
    K.PATHS["profile"] = str(tmp_path)
    return tmp_path


def call(query=""):
    del K.ITEMS[:]
    plugin.run([BASE, "1", "?" + query if query else ""])
    return [(li.label, url, folder) for url, li, folder in K.ITEMS]


def labels(items):
    return [label for label, _, _ in items]


def url_for(items, text):
    return next(url for label, url, _ in items if text in label)


def test_home_screen():
    items = labels(call())
    assert items[0].startswith("[B]Demo home[/B]")
    assert "2 lights on" in items[0]
    for expected in ("Ask Home Hub…", "Rooms", "Routines & scenes", "Turn off all lights", "Settings"):
        assert any(expected in i for i in items), expected
    assert any(i.startswith("Lights") and "(2 on)" in i for i in items)
    assert not any(i.startswith("Favourites") for i in items)  # none yet


def test_rooms_and_room():
    rooms = call("action=rooms")
    assert [l.split("   ")[0] for l in labels(rooms)] == ["Bedroom", "Entrance", "Kitchen", "Living Room", "Outside"]
    living = labels(call("action=room&name=Living+Room"))
    assert living[0] == "Turn off Living Room lights"
    assert any("Ceiling Light" in l and "78%" in l for l in living)


def test_click_toggles_and_refreshes():
    lights = call("action=type&domain=light")
    call(url_for(lights, "Kitchen Light").split("?", 1)[1])
    assert "Container.Refresh" in K.BUILTINS
    assert K.NOTIFICATIONS[-1][1] == "Kitchen Light turned on"
    assert any("Kitchen Light" in l and "100%" in l for l in labels(call("action=type&domain=light")))


def test_unlock_asks_first():
    K.DIALOG_ANSWERS.append(False)
    call("action=press&id=lock.front_door")
    assert "Locked" in labels(call("action=type&domain=lock"))[0]
    K.DIALOG_ANSWERS.append(True)
    call("action=press&id=lock.front_door")
    assert "Unlocked" in labels(call("action=type&domain=lock"))[0]


def test_controls_brightness_and_colour():
    K.DIALOG_ANSWERS.extend([1, 7])  # "Brightness…", then 30%
    call("action=controls&id=light.living_room_lamp")
    assert K.NOTIFICATIONS[-1][1] == "Floor Lamp at 30%"
    K.DIALOG_ANSWERS.extend([2, 3])  # "Colour…", then Red
    call("action=controls&id=light.living_room_lamp")
    assert K.NOTIFICATIONS[-1][1] == "Floor Lamp set to red"


def test_controls_thermostat():
    K.DIALOG_ANSWERS.extend([1, 0])  # "Target temperature…", then the top value (30°)
    call("action=controls&id=climate.living_room")
    assert K.NOTIFICATIONS[-1][1] == "Thermostat set to 30°"


def test_sensor_shows_details():
    call("action=controls&id=sensor.outdoor_temperature")
    kind, text = K.NOTIFICATIONS[-1]
    assert kind == "text" and "8.4°C" in text


def test_favourites():
    call("action=fav&id=light.kitchen&op=add")
    assert any(l.startswith("Favourites") for l in labels(call()))
    assert "Kitchen Light" in labels(call("action=favorites"))[0]
    call("action=fav&id=light.kitchen&op=del")
    assert labels(call("action=favorites")) == []


def test_command_from_keyboard():
    K.KEYBOARD_TEXT[0] = "movie night"
    call("action=command")
    assert K.NOTIFICATIONS[-1][1] == "Movie Night started"
    K.KEYBOARD_TEXT[0] = ""


def test_hide_sensors():
    K.SETTINGS["show_sensors"] = False
    assert not any(l.startswith("Sensors") for l in labels(call()))


def test_home_assistant_error_shows_help():
    K.SETTINGS.update(backend=1, ha_url="", ha_token="")
    items = labels(call())
    assert "URL is not set" in items[0]
    assert "Use the demo home instead" in items


def wait_idle(player):
    deadline = time.time() + 5
    while not player.jobs.empty() and time.time() < deadline:
        time.sleep(0.02)
    time.sleep(0.1)


def test_cinema_service(profile):
    from resources.lib.backends.demo import DemoBackend

    def light(eid):
        return next(d for d in DemoBackend(str(profile / "demo_home.json")).devices() if d.entity_id == eid)

    K.SETTINGS["cinema_area"] = "Living Room"
    player = service.CinemaPlayer()
    player.onAVStarted()
    wait_idle(player)
    assert not light("light.living_room_ceiling").is_on
    player.onPlayBackPaused()
    wait_idle(player)
    assert light("light.living_room_ceiling").brightness_pct == 30
    player.onPlayBackResumed()
    wait_idle(player)
    assert not light("light.living_room_lamp").is_on
    player.onPlayBackStopped()
    wait_idle(player)
    assert light("light.living_room_ceiling").brightness_pct == 78
    assert light("light.living_room_lamp").brightness_pct == 47
    player.shutdown()


def test_cinema_skips_short_videos(profile):
    K.SETTINGS["cinema_min_minutes"] = 10
    player = service.CinemaPlayer()
    player.total_time = 120
    player.onAVStarted()
    assert not player.active
    player.shutdown()
