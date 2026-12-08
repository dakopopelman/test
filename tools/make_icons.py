"""Regenerate the Home Hub add-on artwork (requires Pillow).

    python3 tools/make_icons.py
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugin.program.homehub", "resources")
MEDIA = os.path.join(ROOT, "media")

SS = 4          # supersampling factor
N = 256         # output size
C = N * SS      # canvas size
BG = (30, 37, 48, 255)
ON = (255, 193, 7, 255)
OFF = (150, 158, 170, 255)
ACCENT = (66, 165, 245, 255)
RED = (255, 82, 82, 255)


def p(v):
    return int(v * SS)


def box(x0, y0, x1, y1):
    return [p(x0), p(y0), p(x1), p(y1)]


def tile(color, glow=False):
    img = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box(8, 8, 248, 248), radius=p(56), fill=BG)
    if glow:
        g = Image.new("RGBA", (C, C), (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse(box(48, 48, 208, 208), fill=color[:3] + (70,))
        g = g.filter(ImageFilter.GaussianBlur(p(30)))
        mask = Image.new("L", (C, C), 0)
        ImageDraw.Draw(mask).rounded_rectangle(box(8, 8, 248, 248), radius=p(56), fill=255)
        img.paste(Image.alpha_composite(img, g), (0, 0), mask)
    return img, ImageDraw.Draw(img)


def line(d, pts, col, w):
    d.line([(p(x), p(y)) for x, y in pts], fill=col, width=p(w), joint="curve")
    for x, y in (pts[0], pts[-1]):
        d.ellipse(box(x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=col)


def arc(d, bb, start, end, col, w):
    d.arc(box(*bb), start, end, fill=col, width=p(w))


# -- glyphs ---------------------------------------------------------------------
def g_light(d, c):
    d.ellipse(box(84, 52, 172, 140), fill=c)
    d.polygon([(p(98), p(128)), (p(158), p(128)), (p(150), p(160)), (p(106), p(160))], fill=c)
    d.rounded_rectangle(box(106, 166, 150, 178), radius=p(4), fill=c)
    d.rounded_rectangle(box(112, 184, 144, 196), radius=p(5), fill=c)


def g_switch(d, c):  # power plug
    d.rounded_rectangle(box(80, 96, 176, 168), radius=p(22), fill=c)
    d.rounded_rectangle(box(100, 56, 114, 100), radius=p(5), fill=c)
    d.rounded_rectangle(box(142, 56, 156, 100), radius=p(5), fill=c)
    line(d, [(128, 168), (128, 204)], c, 14)


def g_fan(d, c):
    for k in range(3):
        a = math.radians(k * 120 - 90)
        cx, cy = 128 + 46 * math.cos(a), 128 + 46 * math.sin(a)
        pts = []
        for t in range(0, 361, 10):
            r = math.radians(t)
            x, y = 22 * math.cos(r), 48 * math.sin(r)
            rx = x * math.cos(a + math.pi / 2) - y * math.sin(a + math.pi / 2)
            ry = x * math.sin(a + math.pi / 2) + y * math.cos(a + math.pi / 2)
            pts.append((p(cx + rx), p(cy + ry)))
        d.polygon(pts, fill=c)
    d.ellipse(box(108, 108, 148, 148), fill=BG)
    d.ellipse(box(116, 116, 140, 140), fill=c)


def g_climate(d, c):  # thermometer
    d.rounded_rectangle(box(110, 48, 146, 160), radius=p(18), outline=c, width=p(10))
    d.ellipse(box(94, 140, 162, 208), fill=c)
    d.rounded_rectangle(box(121, 96, 135, 170), radius=p(6), fill=c)
    for y in (70, 92, 114):
        line(d, [(158, y), (176, y)], c, 8)


def g_cover(d, c):  # blinds
    d.rounded_rectangle(box(64, 52, 192, 64), radius=p(4), fill=c)
    for y in range(76, 180, 22):
        d.rounded_rectangle(box(72, y, 184, y + 14), radius=p(4), fill=c)
    line(d, [(128, 64), (128, 204)], BG, 4)


def g_lock(d, c):
    arc(d, (88, 44, 168, 132), 180, 360, c, 16)
    line(d, [(96, 88), (96, 116)], c, 16)
    line(d, [(160, 88), (160, 116)], c, 16)
    d.rounded_rectangle(box(72, 112, 184, 208), radius=p(18), fill=c)
    d.ellipse(box(116, 140, 140, 164), fill=BG)
    d.rectangle(box(123, 156, 133, 184), fill=BG)


def g_lock_open(d, c):
    arc(d, (88, 28, 168, 116), 180, 360, c, 16)
    line(d, [(96, 72), (96, 82)], c, 16)
    d.rounded_rectangle(box(72, 112, 184, 208), radius=p(18), fill=c)
    d.ellipse(box(116, 140, 140, 164), fill=BG)
    d.rectangle(box(123, 156, 133, 184), fill=BG)


def g_media(d, c):  # TV
    d.rounded_rectangle(box(52, 64, 204, 164), radius=p(14), outline=c, width=p(12))
    d.polygon([(p(116), p(94)), (p(116), p(136)), (p(150), p(115))], fill=c)
    line(d, [(96, 196), (160, 196)], c, 12)
    line(d, [(128, 166), (128, 194)], c, 10)


def g_vacuum(d, c):
    d.ellipse(box(56, 56, 200, 200), outline=c, width=p(14))
    d.ellipse(box(104, 80, 152, 128), fill=c)
    line(d, [(88, 160), (168, 160)], c, 12)


def g_camera(d, c):
    d.rounded_rectangle(box(48, 84, 168, 172), radius=p(16), fill=c)
    d.polygon([(p(170), p(128)), (p(208), p(96)), (p(208), p(160))], fill=c)
    d.ellipse(box(90, 110, 126, 146), fill=BG)


def g_toggle(d, c):
    d.rounded_rectangle(box(48, 92, 208, 164), radius=p(36), outline=c, width=p(12))
    d.ellipse(box(132, 104, 184, 152), fill=c)


def g_toggle_off(d, c):
    d.rounded_rectangle(box(48, 92, 208, 164), radius=p(36), outline=c, width=p(12))
    d.ellipse(box(72, 104, 124, 152), fill=c)


def g_sensor(d, c):  # gauge
    arc(d, (52, 60, 204, 212), 150, 390, c, 14)
    line(d, [(128, 136), (164, 96)], c, 12)
    d.ellipse(box(114, 122, 142, 150), fill=c)


def g_binary(d, c):  # door
    d.rounded_rectangle(box(76, 44, 180, 212), radius=p(8), outline=c, width=p(12))
    d.ellipse(box(146, 124, 162, 140), fill=c)


def g_device(d, c):
    d.rounded_rectangle(box(64, 64, 192, 192), radius=p(24), outline=c, width=p(12))
    d.ellipse(box(110, 110, 146, 146), fill=c)


def g_routine(d, c):  # sparkles
    def star(cx, cy, r):
        pts = []
        for k in range(8):
            rr = r if k % 2 == 0 else r * 0.28
            a = math.radians(k * 45 - 90)
            pts.append((p(cx + rr * math.cos(a)), p(cy + rr * math.sin(a))))
        d.polygon(pts, fill=c)
    star(112, 140, 64)
    star(178, 76, 30)


def g_home(d, c):
    d.polygon([(p(128), p(44)), (p(212), p(120)), (p(44), p(120))], fill=c)
    d.rectangle(box(68, 112, 188, 204), fill=c)
    d.rounded_rectangle(box(112, 148, 144, 204), radius=p(6), fill=BG)


def g_room(d, c):  # sofa
    d.rounded_rectangle(box(68, 76, 188, 140), radius=p(18), fill=c)
    d.rounded_rectangle(box(44, 112, 84, 184), radius=p(16), fill=c)
    d.rounded_rectangle(box(172, 112, 212, 184), radius=p(16), fill=c)
    d.rounded_rectangle(box(76, 136, 180, 176), radius=p(10), fill=c)
    line(d, [(64, 184), (64, 200)], c, 10)
    line(d, [(192, 184), (192, 200)], c, 10)


def g_star(d, c):
    pts = []
    for k in range(10):
        r = 84 if k % 2 == 0 else 36
        a = math.radians(k * 36 - 90)
        pts.append((p(128 + r * math.cos(a)), p(134 + r * math.sin(a))))
    d.polygon(pts, fill=c)


def g_command(d, c):  # speech bubble with dots
    d.rounded_rectangle(box(44, 56, 212, 172), radius=p(40), fill=c)
    d.polygon([(p(84), p(160)), (p(76), p(212)), (p(128), p(168))], fill=c)
    for x in (92, 128, 164):
        d.ellipse(box(x - 11, 103, x + 11, 125), fill=BG)


def g_power(d, c):
    arc(d, (60, 64, 196, 200), -60, 240, c, 16)
    line(d, [(128, 48), (128, 124)], c, 16)


def g_settings(d, c):
    for k in range(8):
        a = math.radians(k * 45)
        cx, cy = 128 + 70 * math.cos(a), 128 + 70 * math.sin(a)
        line(d, [(128, 128), (cx, cy)], c, 30)
    d.ellipse(box(66, 66, 190, 190), fill=c)
    d.ellipse(box(104, 104, 152, 152), fill=BG)


def g_alert(d, c):
    d.polygon([(p(128), p(44)), (p(216), p(204)), (p(40), p(204))], fill=c)
    d.rounded_rectangle(box(119, 96, 137, 160), radius=p(8), fill=BG)
    d.ellipse(box(117, 170, 139, 192), fill=BG)


def save(img, name):
    img.resize((N, N), Image.LANCZOS).save(os.path.join(MEDIA, name + ".png"))


def make(name, glyph, color, glow=False):
    img, d = tile(color, glow)
    glyph(d, color)
    save(img, name)


DEVICE_GLYPHS = {
    "light": (g_light, g_light), "switch": (g_switch, g_switch), "fan": (g_fan, g_fan),
    "climate": (g_climate, g_climate), "cover": (g_cover, g_cover), "lock": (g_lock_open, g_lock),
    "media_player": (g_media, g_media), "vacuum": (g_vacuum, g_vacuum), "camera": (g_camera, g_camera),
    "input_boolean": (g_toggle, g_toggle_off), "automation": (g_toggle, g_toggle_off),
    "sensor": (g_sensor, g_sensor), "binary_sensor": (g_binary, g_binary), "device": (g_device, g_device),
    "scene": (g_routine, g_routine), "script": (g_routine, g_routine),
}

UI_GLYPHS = {"home": g_home, "room": g_room, "favorites": g_star, "command": g_command,
             "routine": g_routine, "power": g_power, "settings": g_settings}


def font(size):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def main():
    os.makedirs(MEDIA, exist_ok=True)
    for name, (on, off) in DEVICE_GLYPHS.items():
        make(name + "_on", on, ON, glow=True)
        make(name + "_off", off, OFF)
    for name, glyph in UI_GLYPHS.items():
        make(name, glyph, ACCENT)
    make("alert", g_alert, RED)

    # Add-on icon: house with a glowing bulb window.
    img, d = tile(ACCENT)
    g_home(d, ACCENT)
    d.rounded_rectangle(box(80, 130, 102, 152), radius=p(3), fill=ON)
    d.rounded_rectangle(box(154, 130, 176, 152), radius=p(3), fill=ON)
    solid = Image.new("RGBA", (C, C), BG)  # Kodi wants an opaque add-on icon
    solid.alpha_composite(img)
    solid.convert("RGB").resize((512, 512), Image.LANCZOS).save(os.path.join(ROOT, "icon.png"))

    # Fanart: dark gradient, soft glows, title.
    W, H = 1920, 1080
    fan = Image.new("RGB", (W, H))
    px = fan.load()
    for y in range(H):
        for x in range(0, W):
            t = (x / W) * 0.5 + (y / H) * 0.5
            px[x, y] = (int(14 + 12 * t), int(18 + 14 * t), int(28 + 22 * t))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((1180, 160, 1780, 760), fill=(255, 193, 7, 60))
    gd.ellipse((1380, 420, 1880, 920), fill=(66, 165, 245, 50))
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    fan = Image.alpha_composite(fan.convert("RGBA"), glow)
    logo = img.resize((300, 300), Image.LANCZOS)
    fan.paste(logo, (140, 330), logo)
    fd = ImageDraw.Draw(fan)
    fd.text((480, 370), "Home Hub", font=font(130), fill=(255, 255, 255))
    fd.text((486, 530), "Your smart home on the big screen", font=font(48), fill=(170, 180, 195))
    fan.convert("RGB").save(os.path.join(ROOT, "fanart.jpg"), quality=88)


if __name__ == "__main__":
    main()
