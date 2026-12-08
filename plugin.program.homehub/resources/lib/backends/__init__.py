"""Smart-home backends.

Every backend exposes the same small interface:
    check()   -> human readable connection status
    areas()   -> list[Area]
    devices() -> list[Device]
    call(domain, service, entity_ids=None, **data)
    image_url(device) -> str | None
"""
import os


class BackendError(Exception):
    pass


BACKEND_DEMO = 0
BACKEND_HOMEASSISTANT = 1


def create_backend(kind, profile_dir, ha_url="", ha_token="", verify_ssl=True, timeout=10):
    if kind == BACKEND_HOMEASSISTANT:
        from .homeassistant import HomeAssistantBackend
        return HomeAssistantBackend(ha_url, ha_token, verify_ssl, timeout)
    from .demo import DemoBackend
    return DemoBackend(os.path.join(profile_dir, "demo_home.json") if profile_dir else None)
