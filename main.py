"""One Image: The Fridge at 3 A.M.

A program that draws, entirely with code, one PNG of the inside of a
fridge at 3 a.m. where the food is living its secret night life:

  * top shelf: the milk carton stands guard (helmet + toothpick spear)
    while the eggs sleep in their carton;
  * middle shelf: the leftovers hold a meeting around a plate-table;
  * bottom shelf: the cake pretends it was never touched (one slice
    gone, big innocent eyes) while the pickles play poker in their jar.

No downloaded images, no text carrying the joke -- just the food.
Writes /output/entry.png (1024x1024, well under 1 MiB).
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter

W = H = 1024
OUT = "/output/entry.png"


def rrect(d, box, radius, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def eye(d, cx, cy, r, look=(0, 0), brow=None):
    """A simple cartoon eye: white, pupil, optional angry brow line."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="white", outline="#222222", width=2)
    px, py = cx + look[0], cy + look[1]
    d.ellipse([px - r * 0.45, py - r * 0.45, px + r * 0.45, py + r * 0.45], fill="#222222")
    if brow:
        d.line([cx - r, cy - r - 6, cx + r, cy - r - 6 + brow], fill="#222222", width=4)


def main():
    img = Image.new("RGB", (W, H), (18, 28, 44))
    d = ImageDraw.Draw(img, "RGBA")

    # --- fridge interior: dim blue-grey walls, darker at the edges ---
    for y in range(H):
        t = y / H
        r = int(58 + 46 * (1 - t))
        g = int(96 + 62 * (1 - t))
        b = int(122 + 66 * (1 - t))
        d.line([(0, y), (W, y)], fill=(r, g, b))
    # night shadows in the corners
    d.rectangle([0, 0, 90, H], fill=(10, 18, 30, 110))
    d.rectangle([W - 90, 0, W, H], fill=(10, 18, 30, 110))

    # --- warm fridge bulb glow, top centre ---
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for rad, alpha in [(420, 26), (300, 42), (190, 70), (110, 110)]:
        gd.ellipse([512 - rad, 30 - rad, 512 + rad, 30 + rad], fill=(255, 214, 130, alpha))
    glow = glow.filter(ImageFilter.GaussianBlur(28))
    img.paste(Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    # bulb fixture + bulb
    rrect(d, [462, 18, 562, 62], 12, fill="#3a3f46", outline="#222222", width=3)
    d.ellipse([482, 52, 542, 112], fill="#ffe9a8", outline="#e8b64c", width=3)
    d.ellipse([500, 66, 524, 92], fill="#fff7d6")

    # --- tiny LED clock on the wall: 3:00 ---
    rrect(d, [820, 96, 950, 150], 10, fill="#1c1c22", outline="#444444", width=3)
    d.text((838, 108), "3:00", fill="#ff5a4e")
    d.ellipse([838, 158, 846, 166], fill="#ff5a4e")

    # --- shelves ---
    for y in (350, 610, 880):
        d.rectangle([70, y, 954, y + 22], fill="#e8eef0", outline="#9fb4ba", width=3)
        d.rectangle([70, y + 22, 954, y + 30], fill="#b9c9cd")

    # ================= TOP SHELF: milk on guard, eggs asleep =================
    # egg carton, left
    rrect(d, [120, 268, 330, 350], 14, fill="#d8c9a3", outline="#8a7a52", width=3)
    for i, x in enumerate((150, 210, 270)):
        d.ellipse([x, 226, x + 52, 288], fill="#fff6e0", outline="#c9b183", width=3)
        if i == 1:
            # nightcap on the middle egg
            d.polygon([(x + 8, 244), (x + 44, 244), (x + 26, 214)], fill="#5b7fd4")
            d.ellipse([x + 20, 206, x + 32, 218], fill="#dfe9ff")
    d.text((352, 238), "z", fill="#2c4a6b")
    d.text((372, 222), "z", fill="#2c4a6b")

    # milk carton guard, centre: body, roof, cap, helmet, spear, eyes
    d.polygon([(430, 350), (430, 180), (480, 140), (580, 140), (630, 180), (630, 350)],
              fill="#f4f8ff", outline="#223344", width=4)
    d.polygon([(430, 180), (480, 140), (580, 140), (630, 180)],
              fill="#cfe3f7", outline="#223344", width=3)
    d.rectangle([492, 118, 568, 142], fill="#2e6fb0", outline="#223344", width=3)
    # label
    rrect(d, [452, 230, 608, 318], 8, fill="#2e6fb0")
    d.text((478, 252), "MILK", fill="white")
    # helmet: a steel bowl on the carton roof
    d.pieslice([462, 84, 598, 150], 180, 360, fill="#b9c2cc", outline="#5a646e", width=3)
    d.rectangle([462, 116, 598, 128], fill="#8a939e")
    # eyes, determined, looking right
    eye(d, 492, 205, 15, look=(5, 0), brow=8)
    eye(d, 560, 205, 15, look=(5, 0), brow=-8)
    # toothpick spear in its "hand"
    d.line([648, 330, 700, 170], fill="#c9a86a", width=7)
    d.polygon([(700, 170), (688, 196), (712, 196)], fill="#8f8f8f")
    d.ellipse([636, 316, 664, 344], fill="#f4f8ff", outline="#223344", width=3)

    # butter dish, right of the milk
    rrect(d, [720, 296, 880, 350], 10, fill="#e9edf2", outline="#7d8894", width=3)
    rrect(d, [740, 262, 860, 300], 10, fill="#ffd94d", outline="#c9a227", width=3)
    eye(d, 772, 282, 8, look=(0, 3))
    eye(d, 828, 282, 8, look=(0, 3))

    # ================= MIDDLE SHELF: leftovers' meeting =================
    # plate-table in the centre
    d.ellipse([392, 540, 632, 600], fill="#f2f2ee", outline="#9aa0a6", width=3)
    d.ellipse([430, 552, 594, 588], fill="#dfe5e8")
    # the speaker: a container standing on a jam jar, addressing the table
    rrect(d, [700, 470, 800, 540], 10, fill="#7d4a9e", outline="#3d2350", width=3)
    rrect(d, [690, 540, 810, 610], 12, fill="#c0392b", outline="#5e1a12", width=3)
    d.text((716, 566), "JAM", fill="white")
    eye(d, 730, 500, 12, look=(0, 2))
    eye(d, 772, 500, 12, look=(0, 2))
    d.arc([724, 512, 778, 540], 0, 180, fill="#222222", width=3)
    # little flag of authority
    d.line([752, 470, 752, 420], fill="#5a4632", width=4)
    d.polygon([(752, 420), (792, 432), (752, 444)], fill="#e74c3c")

    # seated containers around the table
    seats = [
        (150, 470, "#e67e22", "ORANGE"),
        (268, 500, "#27ae60", "GREEN"),
        (560, 500, "#2980b9", "BLUE"),
        (250, 540, "#c0392b", "RED"),
    ]
    for x, y, col, _name in seats:
        rrect(d, [x, y, x + 96, y + 74], 10, fill=col, outline="#222222", width=3)
        rrect(d, [x + 6, y - 16, x + 90, y + 6], 8, fill="#f4f4f0", outline="#222222", width=3)
        eye(d, x + 34, y + 40, 10, look=(4, -2))
        eye(d, x + 62, y + 40, 10, look=(4, -2))
    # one container asleep at the meeting, head on the table
    d.ellipse([330, 566, 380, 600], fill="#f1c40f", outline="#7d6608", width=3)

    # ================= BOTTOM SHELF: cake + pickles' poker =================
    # pickle jar, left: two pickles playing cards
    rrect(d, [130, 660, 330, 880], 18, fill=(190, 220, 180, 200), outline="#4a6b43", width=4)
    rrect(d, [150, 640, 310, 668], 8, fill="#8a939e", outline="#4a4f55", width=3)
    # pickles
    d.rounded_rectangle([168, 700, 216, 830], radius=22, fill="#5da244", outline="#2f5c22", width=3)
    d.rounded_rectangle([238, 700, 286, 830], radius=22, fill="#6db356", outline="#2f5c22", width=3)
    eye(d, 188, 736, 9, look=(3, 0))
    eye(d, 262, 736, 9, look=(3, 0))
    # playing cards in front of the jar
    for cx, cy, ang in ((300, 820, -18), (330, 832, 8)):
        card = Image.new("RGBA", (70, 96), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle([4, 4, 66, 92], radius=8, fill="white", outline="#333333", width=3)
        cd.text((22, 30), "A", fill="#c0392b")
        card = card.rotate(ang, expand=True, resample=Image.BICUBIC)
        img.paste(card, (cx, cy), card)
    d = ImageDraw.Draw(img, "RGBA")

    # the cake, right: one slice gone, big innocent eyes
    d.ellipse([560, 836, 880, 884], fill="#f2f2ee", outline="#9aa0a6", width=3)
    # cake body with a wedge cut out on the near side
    d.pieslice([590, 700, 850, 880], 180, 360, fill="#fff3e0", outline="#8a6d3b", width=4)
    d.rectangle([590, 790, 850, 880], fill="#fff3e0", outline="#8a6d3b", width=4)
    # the missing slice: dark empty wedge on the right side + crumbs
    d.polygon([(790, 790), (850, 790), (850, 880), (790, 880)], fill="#2c3e50")
    d.polygon([(790, 790), (830, 830), (790, 880)], fill="#1c2833")
    for cx, cy, r in ((772, 886, 4), (744, 892, 3), (718, 884, 4), (692, 894, 3)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#8a6d3b")
    # frosting top + cherry
    d.pieslice([590, 700, 850, 800], 180, 360, fill="#ff8fb3", outline="#8a6d3b", width=3)
    d.ellipse([700, 668, 740, 708], fill="#d21f3c", outline="#7d1020", width=3)
    d.arc([724, 668, 760, 690], 270, 20, fill="#2f7d32", width=4)
    # innocent eyes on the cake's front
    eye(d, 660, 826, 17, look=(0, 4))
    eye(d, 770, 826, 17, look=(0, 4))
    d.arc([700, 846, 740, 872], 0, 180, fill="#222222", width=3)

    # --- soft vignette so the bulb glow reads as the light source ---
    vig = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-220, -260, W + 220, H + 260], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(120))
    dark = Image.new("RGB", (W, H), (6, 10, 20))
    img = Image.composite(img, dark, vig)
    img.save("/tmp/_fridge_preview.png")

    # --- write the real output: direct write, explicit 0644 ---
    os.makedirs("/output", exist_ok=True)
    img.save(OUT, format="PNG", optimize=True)
    os.chmod(OUT, 0o644)
    size = os.path.getsize(OUT)
    assert size <= 1_048_576, f"entry.png too big: {size}"
    print(f"Wrote {OUT}: {img.size[0]}x{img.size[1]}, {size} bytes")


if __name__ == "__main__":
    main()
