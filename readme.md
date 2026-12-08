# Home Hub for Kodi

This repository contains **[Home Hub](plugin.program.homehub/README.md)**, a
Kodi add-on for controlling your smart home from the TV: lights, plugs,
thermostats, blinds, locks, media players and routines. It also has typed or
dictated commands and a "cinema mode" that dims the lights while a film plays.

* Add-on source: [`plugin.program.homehub/`](plugin.program.homehub)
* Build an installable zip: `python3 tools/build_zip.py`, which writes `dist/plugin.program.homehub-<version>.zip`
* Run the tests: `cd plugin.program.homehub && python3 -m pytest -q`

The original static-site starter is still in `src/` (start it with `npm start`).
