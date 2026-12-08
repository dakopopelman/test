"""Tests for the Kodi-independent parts: demo home, actions, command parser, HA client."""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from resources.lib import actions, commands  # noqa: E402
from resources.lib.backends import BackendError, create_backend  # noqa: E402
from resources.lib.backends.demo import DemoBackend  # noqa: E402
from resources.lib.backends.homeassistant import HomeAssistantBackend  # noqa: E402


@pytest.fixture
def home(tmp_path):
    return DemoBackend(str(tmp_path / "demo.json"))


def dev(backend, eid):
    return next(d for d in backend.devices() if d.entity_id == eid)


def say(backend, text):
    return commands.run(text, backend, backend.devices(), backend.areas())


# -- demo home & actions ------------------------------------------------------------
def test_demo_state_persists(tmp_path):
    path = str(tmp_path / "demo.json")
    b = DemoBackend(path)
    actions.primary_action(b, dev(b, "light.kitchen"))
    assert dev(DemoBackend(path), "light.kitchen").is_on


def test_primary_actions(home):
    assert actions.primary_action(home, dev(home, "light.living_room_ceiling")) == "Ceiling Light turned off"
    assert actions.primary_action(home, dev(home, "lock.front_door")) == "Front Door unlocked"
    assert dev(home, "lock.front_door").state == "unlocked"
    actions.primary_action(home, dev(home, "cover.bedroom_curtains"))
    assert dev(home, "cover.bedroom_curtains").state == "open"
    actions.primary_action(home, dev(home, "media_player.living_room_tv"))
    assert dev(home, "media_player.living_room_tv").state == "paused"


def test_brightness_and_status(home):
    lamp = dev(home, "light.living_room_lamp")
    actions.set_brightness(home, lamp, 40)
    lamp = dev(home, "light.living_room_lamp")
    assert lamp.brightness_pct == 40 and lamp.status_text() == "40%"
    actions.set_brightness(home, lamp, 0)
    assert dev(home, "light.living_room_lamp").status_text() == "Off"


def test_climate_status(home):
    t = dev(home, "climate.living_room")
    assert t.status_text() == "20.5°C · Heat · → 21.5°C"
    actions.set_temperature(home, t, 19)
    assert dev(home, "climate.living_room").attributes["temperature"] == 19


def test_scene_applies(home):
    actions.primary_action(home, dev(home, "scene.good_night"))
    assert dev(home, "light.bedside").brightness_pct == 10
    assert not dev(home, "light.living_room_ceiling").is_on
    assert dev(home, "lock.front_door").state == "locked"


def test_turn_off_all_lights(home):
    n = actions.turn_off_domain(home, home.devices(), "light")
    assert n == 2
    assert not any(d.is_on for d in home.devices() if d.domain == "light")


def test_cinema_snapshot_and_restore(home):
    actions.set_brightness(home, dev(home, "light.kitchen"), 70)
    n = actions.cinema_start(home, home.devices(), "Living Room", 0)
    assert n == 2
    assert not dev(home, "light.living_room_lamp").is_on
    assert dev(home, "light.kitchen").brightness_pct == 70  # other rooms untouched
    actions.dim_lights(home, actions.cinema_lights(home.devices(), "living room"), 30)
    assert dev(home, "light.living_room_ceiling").brightness_pct == 30
    actions.cinema_restore(home)
    assert dev(home, "light.living_room_ceiling").brightness_pct == 78
    assert dev(home, "light.living_room_lamp").brightness_pct == 47


# -- commands -----------------------------------------------------------------------
@pytest.mark.parametrize("text, check", [
    ("turn on the kitchen light", lambda b: dev(b, "light.kitchen").is_on),
    ("Hey Home, switch off the floor lamp", lambda b: not dev(b, "light.living_room_lamp").is_on),
    ("kitchen lights on", lambda b: dev(b, "light.kitchen").is_on),
    ("turn on the bedroom", lambda b: dev(b, "light.bedroom").is_on and dev(b, "light.bedside").is_on),
    ("lights off", lambda b: not any(d.is_on for d in b.devices() if d.domain == "light")),
    ("turn everything off", lambda b: not dev(b, "media_player.living_room_tv").is_on),
    ("dim the floor lamp to 30%", lambda b: dev(b, "light.living_room_lamp").brightness_pct == 30),
    ("set the thermostat to 23", lambda b: dev(b, "climate.living_room").attributes["temperature"] == 23),
    ("set living room to 18 degrees", lambda b: dev(b, "climate.living_room").attributes["temperature"] == 18),
    ("make the bedside lamp blue", lambda b: dev(b, "light.bedside").attributes["rgb_color"] == [0, 0, 255]),
    ("open the curtains", lambda b: dev(b, "cover.bedroom_curtains").state == "open"),
    ("set the blinds to 40%", lambda b: dev(b, "cover.living_room_blinds").attributes["current_position"] == 40),
    ("unlock the front door", lambda b: dev(b, "lock.front_door").state == "unlocked"),
    ("movie night", lambda b: dev(b, "cover.living_room_blinds").state == "closed"),
    ("run leaving home", lambda b: dev(b, "climate.living_room").attributes["temperature"] == 16),
    ("set bedroom fan speed to 70", lambda b: dev(b, "fan.bedroom").attributes["percentage"] == 70),
    ("set tv volume to 20", lambda b: dev(b, "media_player.living_room_tv").attributes["volume_level"] == 0.2),
])
def test_commands(home, text, check):
    result = say(home, text)
    assert result.ok, result.message
    assert check(home), result.message


@pytest.mark.parametrize("text, expected", [
    ("what's the temperature in the kitchen", "22.1°C"),
    ("how warm is it outside", "8.4°C"),
    ("is the front door locked", "Locked"),
    ("which lights are on", "Ceiling Light"),
])
def test_questions(home, text, expected):
    result = say(home, text)
    assert result.ok and expected in result.message, result.message


def test_unknown_command(home):
    assert not say(home, "order a pizza").ok
    assert not say(home, "").ok


def test_already_on(home):
    assert say(home, "turn on the ceiling light").message == "Ceiling Light is already on"


# -- Home Assistant client against a fake server --------------------------------
class FakeHA(BaseHTTPRequestHandler):
    calls = []
    states = [
        {"entity_id": "light.desk", "state": "on", "attributes": {"friendly_name": "Desk", "brightness": 128}},
        {"entity_id": "switch.kettle", "state": "off", "attributes": {"friendly_name": "Kettle"}},
        {"entity_id": "scene.relax", "state": "2026-01-01", "attributes": {"friendly_name": "Relax"}},
    ]

    def log_message(self, *a):
        pass

    def _reply(self, code, body, ctype="application/json"):
        data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Authorization") != "Bearer secret":
            return self._reply(401, {"message": "unauthorized"})
        if self.path == "/api/config":
            return self._reply(200, {"location_name": "Test Home", "version": "2026.12.0"})
        if self.path == "/api/states":
            return self._reply(200, self.states)
        self._reply(404, {})

    def do_POST(self):
        if self.headers.get("Authorization") != "Bearer secret":
            return self._reply(401, {"message": "unauthorized"})
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or b"{}")
        FakeHA.calls.append((self.path, body))
        if self.path == "/api/template":
            assert "areas()" in body["template"]
            return self._reply(200, '[{"id":"office","name":"Office","entities":["light.desk"]}]', "text/plain")
        return self._reply(200, [])


@pytest.fixture
def ha_server():
    server = HTTPServer(("127.0.0.1", 0), FakeHA)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    FakeHA.calls = []
    yield "http://127.0.0.1:%d" % server.server_port
    server.shutdown()


def test_ha_backend(ha_server):
    b = create_backend(1, None, ha_url=ha_server + "/", ha_token="secret")
    assert b.check() == "Connected to Test Home (Home Assistant 2026.12.0)"
    devices = {d.entity_id: d for d in b.devices()}
    assert devices["light.desk"].area == "Office"
    assert devices["light.desk"].status_text() == "50%"
    assert devices["switch.kettle"].area is None
    actions.set_brightness(b, devices["light.desk"], 80)
    assert FakeHA.calls[-1] == ("/api/services/light/turn_on", {"entity_id": "light.desk", "brightness_pct": 80})
    result = say(b, "turn on the kettle")
    assert result.ok
    assert FakeHA.calls[-1] == ("/api/services/switch/turn_on", {"entity_id": "switch.kettle"})


def test_ha_bad_token(ha_server):
    b = HomeAssistantBackend(ha_server, "wrong")
    with pytest.raises(BackendError, match="401"):
        b.devices()


def test_ha_unreachable():
    b = HomeAssistantBackend("http://127.0.0.1:9", "x", timeout=2)
    with pytest.raises(BackendError, match="Cannot reach"):
        b.check()


def test_ha_requires_settings():
    with pytest.raises(BackendError, match="URL"):
        HomeAssistantBackend("", "x")
    with pytest.raises(BackendError, match="token"):
        HomeAssistantBackend("http://h:8123", "")
