# Home Hub: a smart-home dashboard add-on for Kodi

Home Hub puts your smart home on the TV, in the spirit of a smart-home app but
built for the remote: browse rooms and device types, switch and dim lights,
change colours, set the thermostat, open blinds, lock doors and run routines.
You can also type (or dictate) commands such as *"turn off the kitchen lights"*.

![Home screen](resources/screenshots/screenshot-01-home.jpg)

## Features

| | |
|---|---|
| **Home screen** | A status line (lights on, indoor temperature, unlocked doors, open windows), favourites, rooms, routines and one folder per device type with an "on" count. |
| **One-click control** | Clicking a device runs its main action: toggle a light, plug or fan, open or close a blind, lock or unlock a door, play or pause a TV, start a vacuum, run a scene. |
| **Full controls** | Long-press, or press the menu key, and choose **Controls…** for brightness, colour and white temperature, fan speed, thermostat target and mode, blind position, or media volume. Sensors show all their details. |
| **Rooms** | Every room with a device count, lights on and its temperature. Rooms have "turn all lights on/off" shortcuts. |
| **Favourites** | Pin any device to the top of the home screen. |
| **Ask Home Hub** | Commands in plain English: `turn off the kitchen lights`, `dim the floor lamp to 30%`, `set the thermostat to 21`, `make the bedside lamp blue`, `open the curtains`, `lock the front door`, `movie night`, `what's the temperature outside`, `which lights are on`. |
| **Cinema mode** | A background service dims a room's lights when a video starts, brings them up to a set level on pause, and restores every light exactly as it was when you stop. Short clips and trailers are ignored. |
| **Demo home** | A simulated 5-room home, so you can try everything without any hardware. |

## Connecting your devices

Google doesn't offer a public API for controlling Google Home devices from a TV
app like Kodi, so Home Hub connects to **[Home Assistant](https://www.home-assistant.io/)**,
the free, open-source smart-home hub. Home Assistant supports over 2,000 brands
(Google Nest, Chromecast, Philips Hue, IKEA, TP-Link, Shelly, Sonos, Tuya,
Zigbee, Z-Wave, Matter and more), so any device you can add there appears in
Kodi.

1. In Home Assistant, open your **profile → Security → Long-lived access tokens → Create token**, then copy the token.
2. In Kodi, open **Home Hub → Settings → Connection**:
   * **Smart-home system:** Home Assistant
   * **Home Assistant address:** e.g. `http://homeassistant.local:8123` or `http://192.168.1.20:8123`
   * **Long-lived access token:** paste the token.
3. Choose **Test connection**.

Home Hub uses Home Assistant's own areas as rooms and its scenes and scripts as
routines.

## Installing

Requires Kodi 20 "Nexus" or newer, on any platform.

1. Build the zip (or download one from a release):

   ```bash
   python3 tools/build_zip.py
   ```

   This creates `dist/plugin.program.homehub-1.0.0.zip`.
2. Copy the zip to the Kodi device.
3. In Kodi: **Settings → System → Add-ons → Unknown sources: on**.
4. **Settings → Add-ons → Install from zip file**, and pick the zip.
5. Open it from **Add-ons → Program add-ons → Home Hub**.

Tip: to open Home Hub with one button, add it to Kodi's favourites (it's a
program add-on, so Kodi's own "Add to favourites" works), or map a remote key
to `RunAddon(plugin.program.homehub)` with the Keymap Editor add-on.

## Remote and voice tips

* **OK / Enter** runs the device's main action. **Menu** (`C` on a keyboard, long-press on touch) opens **Controls…** and the pin/unpin options.
* **Ask Home Hub…** opens Kodi's keyboard. On Android TV, the keyboard's microphone lets you speak the command. With the Kore or Yatse remote apps you can type it from your phone.
* Automations can call commands directly:
  `RunPlugin(plugin://plugin.program.homehub/?action=command&text=movie%20night)`

## Development

```
plugin.program.homehub/
├── addon.xml, default.py, service.py   Kodi entry points
├── resources/lib/
│   ├── plugin.py      Kodi UI: screens, dialogs, favourites
│   ├── service.py     cinema mode (xbmc.Player callbacks)
│   ├── actions.py     device actions (no Kodi imports)
│   ├── commands.py    natural-language command parser
│   ├── devices.py     device model and status text
│   └── backends/      homeassistant.py (REST API), demo.py (simulated home)
├── resources/settings.xml, language/   settings and strings
└── tests/             pytest suite with fake Kodi modules and a fake Home Assistant server
```

```bash
cd plugin.program.homehub && python3 -m pytest -q
```

```bash
python3 tools/make_icons.py
```

`make_icons.py` regenerates the icon set and artwork (needs Pillow).

Adding another hub (for example a cloud API) means writing one class with
`check()`, `areas()`, `devices()`, `call()` and `image_url()`; see
`resources/lib/backends/__init__.py`.

Not affiliated with Google or Home Assistant.
