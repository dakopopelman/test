"""Package the add-on as an installable Kodi zip: dist/plugin.program.homehub-<version>.zip

    python3 tools/build_zip.py
"""
import os
import re
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ADDON_ID = "plugin.program.homehub"
SRC = os.path.join(ROOT, ADDON_ID)
SKIP_DIRS = {"tests", "__pycache__", ".pytest_cache"}


def main():
    with open(os.path.join(SRC, "addon.xml")) as f:
        version = re.search(r'<addon[^>]*\sversion="([^"]+)"', f.read()).group(1)
    out_dir = os.path.join(ROOT, "dist")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "%s-%s.zip" % (ADDON_ID, version))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, dirs, files in os.walk(SRC):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for name in sorted(files):
                if name.endswith((".pyc", ".pyo")):
                    continue
                path = os.path.join(folder, name)
                z.write(path, os.path.join(ADDON_ID, os.path.relpath(path, SRC)))
    print(out)


if __name__ == "__main__":
    main()
