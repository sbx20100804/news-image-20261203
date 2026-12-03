#!/usr/bin/env python3
"""Draw the 3 December 2026 world-news front page (1024x1024 PNG).

One image, six stories, all drawn from press reports in the
3 December 2026 news cycle. Flat vector-style art drawn with PIL
only, so the file stays small and the text stays crisp at any size.
"""

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
PAPER = (248, 245, 236)
INK = (20, 20, 20)
MUTED = (96, 90, 78)
CARD = (255, 255, 255)
BORDER = (206, 199, 182)
RED = (179, 39, 30)

DEJAVU = "/usr/share/fonts/truetype/dejavu"


def font(bold, size):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(f"{DEJAVU}/{name}", size)


def wrap(draw, text, fnt, width):
    """Greedy word wrap returning a list of lines that fit `width` px."""
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=fnt) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_lines(draw, lines, x, y, fnt, fill, leading):
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += leading
    return y


# --- pictograms: white shapes on a coloured 64x64 tile -------------------
def icon_train(d, x, y, s):
    # front of a train: body, windshield, headlights, rails
    d.rounded_rectangle([x + 10, y + 8, x + s - 10, y + 44], radius=8,
                        outline="white", width=4)
    d.rectangle([x + 16, y + 14, x + s - 16, y + 28], fill="white")
    d.ellipse([x + 16, y + 34, x + 24, y + 42], fill="white")
    d.ellipse([x + s - 24, y + 34, x + s - 16, y + 42], fill="white")
    d.line([(x + 14, y + 50), (x + 10, y + 58)], fill="white", width=4)
    d.line([(x + s - 14, y + 50), (x + s - 10, y + 58)], fill="white", width=4)
    d.line([(x + 8, y + 58), (x + s - 8, y + 58)], fill="white", width=3)


def icon_talks(d, x, y, s):
    # two overlapping speech bubbles: direct talks
    d.rounded_rectangle([x + 6, y + 10, x + 38, y + 34], radius=8,
                        outline="white", width=4)
    d.polygon([(x + 14, y + 34), (x + 14, y + 44), (x + 22, y + 34)],
              fill="white")
    d.rounded_rectangle([x + 26, y + 26, x + 58, y + 50], radius=8,
                        fill="white")
    d.polygon([(x + 44, y + 50), (x + 44, y + 58), (x + 52, y + 50)],
              fill="white")
    d.line([(x + 12, y + 18), (x + 32, y + 18)], fill="white", width=3)
    d.line([(x + 12, y + 25), (x + 32, y + 25)], fill="white", width=3)


def icon_medal(d, x, y, s):
    # laurel medal: ribbon, ring, star
    d.polygon([(x + 18, y + 6), (x + 30, y + 6), (x + 26, y + 26),
               (x + 14, y + 26)], fill="white")
    d.polygon([(x + 34, y + 6), (x + 46, y + 6), (x + 50, y + 26),
               (x + 38, y + 26)], fill="white")
    d.ellipse([x + 14, y + 24, x + 50, y + 58], outline="white", width=4)
    d.polygon([(x + 32, y + 32), (x + 35, y + 39), (x + 42, y + 39),
               (x + 37, y + 44), (x + 39, y + 51), (x + 32, y + 47),
               (x + 25, y + 51), (x + 27, y + 44), (x + 22, y + 39),
               (x + 29, y + 39)], fill="white")


def icon_cross(d, x, y, s):
    # white cross: hospital
    d.rectangle([x + 27, y + 8, x + 37, y + 56], fill="white")
    d.rectangle([x + 8, y + 27, x + 56, y + 37], fill="white")


def icon_rain(d, x, y, s):
    # rain cloud: puffy cloud, three rain strokes
    d.ellipse([x + 8, y + 14, x + 30, y + 34], fill="white")
    d.ellipse([x + 22, y + 8, x + 46, y + 34], fill="white")
    d.ellipse([x + 38, y + 16, x + 56, y + 34], fill="white")
    d.rectangle([x + 8, y + 26, x + 56, y + 34], fill="white")
    for rx in (16, 32, 48):
        d.line([(x + rx, y + 42), (x + rx - 4, y + 54)], fill="white", width=4)


def icon_thermo(d, x, y, s):
    # thermometer: tube, bulb, tick marks
    d.rounded_rectangle([x + 26, y + 6, x + 38, y + 44], radius=8,
                        outline="white", width=4)
    d.ellipse([x + 20, y + 38, x + 44, y + 58], fill="white")
    d.line([(x + 32, y + 12), (x + 32, y + 40)], fill="white", width=5)
    for ty in (16, 24, 32):
        d.line([(x + 38, y + ty), (x + 46, y + ty)], fill="white", width=3)


STORIES = [
    dict(tag="ASIA", colour=(31, 58, 95), icon=icon_train,
         head="Kim heads home after historic Beijing visit",
         body="Kim ends the first North Korean state visit to China "
              "in 44 years."),
    dict(tag="MIDDLE EAST", colour=(15, 107, 92), icon=icon_talks,
         head="Lebanon and Israel hold first civilian talks",
         body="Civilian officials meet in Naqoura — first direct "
              "contact in decades."),
    dict(tag="EUROPE", colour=(176, 141, 0), icon=icon_medal,
         head="Norway ousts Nobel Peace Prize chief",
         body="Labour denies the chair a second term — a first in "
              "the prize's 125 years."),
    dict(tag="AMERICAS", colour=(179, 39, 30), icon=icon_cross,
         head="Haiti's main hospital reopens after two years",
         body="First patients in two years arrive as security forces "
              "push gangs back."),
    dict(tag="N. AMERICA", colour=(47, 93, 138), icon=icon_rain,
         head="Storm floods Southern California",
         body="El Niño storm dumps 10 inches of rain; two dead, "
              "dozens rescued."),
    dict(tag="CLIMATE", colour=(194, 94, 0), icon=icon_thermo,
         head="November: first month ever past 2°C warming",
         body="November averaged 2.05°C above pre-industrial levels, "
              "says Copernicus."),
]

ALSO = ("EU boards shadow-fleet tanker off Oman  •  Oxford names "
        "'slopaganda' Word of the Year  •  India–New Zealand Test "
        "ends in a draw")


def main():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # ---- masthead ------------------------------------------------------
    cx = W // 2
    f_kick = font(True, 21)
    kick = "THE WORLD IN ONE PAGE"
    d.text((cx - d.textlength(kick, font=f_kick) / 2, 28), kick,
           font=f_kick, fill=MUTED)
    f_date = font(True, 78)
    date = "3 DECEMBER 2026"
    d.text((cx - d.textlength(date, font=f_date) / 2, 54), date,
           font=f_date, fill=INK)
    f_sub = font(False, 26)
    sub = "Thursday  ·  Six stories that defined the day"
    d.text((cx - d.textlength(sub, font=f_sub) / 2, 148), sub,
           font=f_sub, fill=MUTED)
    d.line([(32, 192), (992, 192)], fill=RED, width=4)
    d.line([(32, 201), (992, 201)], fill=INK, width=2)

    # ---- story grid ----------------------------------------------------
    cw, ch, gap = 309, 296, 16
    top = 218
    f_tag = font(True, 19)
    f_head = font(True, 28)
    f_body = font(False, 20)
    for i, s in enumerate(STORIES):
        x = 32 + (i % 3) * (cw + gap)
        y = top + (i // 3) * (ch + gap)
        d.rectangle([x, y, x + cw, y + ch], fill=CARD, outline=BORDER, width=2)
        # icon tile
        d.rectangle([x + 16, y + 16, x + 80, y + 80], fill=s["colour"])
        s["icon"](d, x + 16, y + 16, 64)
        # region tag, right of the icon
        tag = s["tag"]
        d.text((x + cw - 16 - d.textlength(tag, font=f_tag), y + 32), tag,
               font=f_tag, fill=s["colour"])
        # headline + body (guard: never silently cut a sentence short)
        inner = cw - 32
        hy = y + 96
        head_lines = wrap(d, s["head"], f_head, inner)
        body_lines = wrap(d, s["body"], f_body, inner)
        assert len(head_lines) <= 3, f"headline too long: {s['head']}"
        assert len(body_lines) <= 3, f"body too long: {s['body']}"
        hy = draw_lines(d, head_lines, x + 16, hy, f_head, INK, 33)
        draw_lines(d, body_lines, x + 16, hy + 10, f_body, (51, 48, 42), 25)

    # ---- also strip ----------------------------------------------------
    ay = 846
    d.line([(32, ay), (992, ay)], fill=BORDER, width=2)
    f_also = font(True, 20)
    label = "ALSO IN THE NEWS"
    d.text((32, ay + 14), label, font=f_also, fill=RED)
    f_item = font(False, 20)
    iy = ay + 44
    for line in wrap(d, ALSO, f_item, 960):
        d.text((32, iy), line, font=f_item, fill=(51, 48, 42))
        iy += 27

    # ---- footer --------------------------------------------------------
    f_foot = font(False, 17)
    foot = ("Compiled from wire and press reports in the 3 December 2026 "
            "news cycle.")
    fw = d.textlength(foot, font=f_foot)
    d.text(((W - fw) / 2, 968), foot, font=f_foot, fill=MUTED)

    img.save("entry.png", optimize=True)
    print("saved entry.png", img.size)


if __name__ == "__main__":
    main()
