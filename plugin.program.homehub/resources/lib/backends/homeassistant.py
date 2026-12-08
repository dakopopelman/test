"""Home Assistant REST API backend.

Uses only the standard library so the add-on has no extra Kodi dependencies.
Docs: https://developers.home-assistant.io/docs/api/rest/
"""
import json
import ssl
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from ..devices import Area, Device
from . import BackendError

# Renders every area with its entities (device-level areas included) as JSON.
_AREAS_TEMPLATE = (
    '[{% for a in areas() %}{"id":{{ a|tojson }},'
    '"name":{{ area_name(a)|tojson }},'
    '"entities":{{ area_entities(a)|tojson }}}'
    '{% if not loop.last %},{% endif %}{% endfor %}]'
)


class HomeAssistantBackend(object):
    name = "Home Assistant"

    def __init__(self, url, token, verify_ssl=True, timeout=10):
        if not url:
            raise BackendError("Home Assistant URL is not set. Open the add-on settings.")
        if not token:
            raise BackendError("Home Assistant access token is not set. Open the add-on settings.")
        self.url = url.rstrip("/")
        self.token = token.strip()
        self.timeout = timeout
        self._ctx = None
        if self.url.startswith("https") and not verify_ssl:
            self._ctx = ssl.create_default_context()
            self._ctx.check_hostname = False
            self._ctx.verify_mode = ssl.CERT_NONE
        self._areas = None

    # -- HTTP ------------------------------------------------------------------
    def _request(self, method, path, payload=None, raw=False):
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = Request(self.url + path, data=data, method=method)
        req.add_header("Authorization", "Bearer " + self.token)
        req.add_header("Content-Type", "application/json")
        try:
            with urlopen(req, timeout=self.timeout, context=self._ctx) as resp:
                body = resp.read().decode("utf-8")
        except HTTPError as e:
            if e.code == 401:
                raise BackendError("Home Assistant rejected the access token (401).")
            raise BackendError("Home Assistant error %d on %s" % (e.code, path))
        except (URLError, OSError) as e:
            raise BackendError("Cannot reach Home Assistant at %s (%s)" % (self.url, getattr(e, "reason", e)))
        if raw:
            return body
        return json.loads(body) if body else None

    # -- backend interface -----------------------------------------------------
    def check(self):
        info = self._request("GET", "/api/config")
        return "Connected to %s (Home Assistant %s)" % (
            info.get("location_name", "home"), info.get("version", "?"))

    def areas(self):
        if self._areas is None:
            try:
                text = self._request("POST", "/api/template",
                                     {"template": _AREAS_TEMPLATE}, raw=True)
                self._areas = [Area(a["id"], a["name"], a["entities"])
                               for a in json.loads(text)]
            except (BackendError, ValueError, KeyError):
                # Older Home Assistant versions without area templates.
                self._areas = []
        return self._areas

    def devices(self):
        area_of = {}
        for area in self.areas():
            for eid in area.entity_ids:
                area_of[eid] = area.name
        return [Device.from_state(s, area_of.get(s["entity_id"]))
                for s in self._request("GET", "/api/states")]

    def call(self, domain, service, entity_ids=None, **data):
        payload = dict(data)
        if entity_ids is not None:
            payload["entity_id"] = entity_ids
        self._request("POST", "/api/services/%s/%s" % (domain, service), payload)

    def image_url(self, device):
        """Absolute URL of an entity picture (camera snapshots, album art)."""
        pic = device.attributes.get("entity_picture")
        if not pic:
            return None
        return pic if pic.startswith("http") else self.url + pic
