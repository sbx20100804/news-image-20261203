#!/usr/bin/env python3
"""Render the 3 December 2026 newspaper front page for news-image-20261203.

The picture is a single 1024 by 1024 sheet: a masthead with the date, a
three-by-two grid of story cards, an "also in the news" strip and a small
colophon line at the bottom.  Every card carries one region label, one
hand-drawn pictogram, a headline and a short summary.

Run it from the work directory and it writes ``entry.png`` next to itself.
Only Pillow is needed; everything else is the standard library.
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# Sheet geometry
# ---------------------------------------------------------------------------

SHEET_WIDTH = 1024
SHEET_HEIGHT = 1024

# Cream paper, near-black ink, warm grey for secondary text.
PAPER_SHADE = (248, 244, 234)
INK_SHADE = (25, 25, 25)
FADED_SHADE = (107, 101, 88)
CARD_LINE_SHADE = (196, 186, 164)
RULE_RED = (166, 30, 30)

# The grid leaves a 34 px frame around the page and 16 px gutters.
FRAME = 34
GUTTER = 16
CARD_WIDTH = (SHEET_WIDTH - 2 * FRAME - 2 * GUTTER) // 3
CARD_HEIGHT = 304
GRID_TOP = 214
ROW_STEP = CARD_HEIGHT + GUTTER

# Inside a card: padding, pictogram tile size, headline/body type sizes.
CARD_PAD = 18
TILE_EDGE = 60
HEADLINE_PT = 27
BODY_PT = 19
HEADLINE_LEADING = 33
BODY_LEADING = 25

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


# ---------------------------------------------------------------------------
# The six stories of the day
# ---------------------------------------------------------------------------

# Each entry: region tag, tile colour, pictogram key, headline, summary.
# Headlines and summaries are kept to three wrapped lines at the sizes above.
DAY_STORIES = [
    {
        "region": "ASIA",
        "tile": (31, 56, 100),
        "glyph": "train",
        "headline": "Kim heads home after historic Beijing visit",
        "summary": "Kim ends the first North Korean state visit to China in 44 years.",
    },
    {
        "region": "MIDDLE EAST",
        "tile": (15, 118, 110),
        "glyph": "chat",
        "headline": "Lebanon and Israel hold first civilian talks",
        "summary": "Civilian officials meet in Naqoura \u2014 first direct contact in decades.",
    },
    {
        "region": "EUROPE",
        "tile": (161, 98, 7),
        "glyph": "medal",
        "headline": "Norway ousts Nobel Peace Prize chief",
        "summary": "Labour denies the chair a second term \u2014 a first in the prize\u2019s 125 years.",
    },
    {
        "region": "AMERICAS",
        "tile": (185, 28, 28),
        "glyph": "cross",
        "headline": "Haiti\u2019s main hospital reopens after two years",
        "summary": "First patients in two years arrive as security forces push gangs back.",
    },
    {
        "region": "N. AMERICA",
        "tile": (29, 78, 216),
        "glyph": "rain",
        "headline": "Storm floods Southern California",
        "summary": "El Ni\u00f1o storm dumps 10 inches of rain; two dead, dozens rescued.",
    },
    {
        "region": "CLIMATE",
        "tile": (194, 65, 12),
        "glyph": "thermo",
        "headline": "November: first month ever past 2\u00b0C warming",
        "summary": "November averaged 2.05\u00b0C above pre-industrial levels, says Copernicus.",
    },
]

ALSO_ITEMS = (
    "EU boards shadow-fleet tanker off Oman",
    "Oxford names \u2018slopaganda\u2019 Word of the Year",
    "India\u2013New Zealand Test ends in a draw",
)

MASTHEAD_KICKER = "THE WORLD IN ONE PAGE"
MASTHEAD_DATE = "3 DECEMBER 2026"
MASTHEAD_SUBLINE = "Thursday  \u00b7  Six stories that defined the day"
ALSO_HEADING = "ALSO IN THE NEWS"
COLOPHON = "Compiled from wire and press reports in the 3 December 2026 news cycle."


# ---------------------------------------------------------------------------
# Type helpers
# ---------------------------------------------------------------------------

def pick_typeface(point_size: int, heavy: bool = False) -> ImageFont.FreeTypeFont:
    """Load a DejaVu face; bold when ``heavy`` is true."""
    name = "DejaVuSans-Bold.ttf" if heavy else "DejaVuSans.ttf"
    return ImageFont.truetype(str(FONT_DIR / name), point_size)


def fold_text(
    sentence: str, face: ImageFont.FreeTypeFont, max_width: int
) -> list[str]:
    """Greedy word wrap: pack words onto lines that fit ``max_width``."""
    lines: list[str] = []
    current = ""
    for word in sentence.split():
        trial = word if not current else current + " " + word
        if face.getlength(trial) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def centred_x(draw: ImageDraw.ImageDraw, text: str, face: ImageFont.FreeTypeFont) -> int:
    """Left x so ``text`` in ``face`` is centred on the sheet."""
    span = draw.textlength(text, font=face)
    return int((SHEET_WIDTH - span) / 2)


# ---------------------------------------------------------------------------
# Pictograms — every coordinate is relative to the tile origin (ox, oy)
# ---------------------------------------------------------------------------

def paint_train(canvas: ImageDraw.ImageDraw, ox: int, oy: int, tile: tuple) -> None:
    """Front of a train: white body, dark windshield, two wheels, a rail."""
    canvas.rounded_rectangle(
        [ox + 9, oy + 8, ox + 51, oy + 44], radius=7, fill=(255, 255, 255)
    )
    # Windshield cut out of the body in the tile colour.
    canvas.rectangle([ox + 15, oy + 14, ox + 45, oy + 28], fill=tile)
    # Two headlights and two wheels, also in the tile colour.
    for cx in (ox + 17, ox + 43):
        canvas.ellipse([cx - 3, oy + 34, cx + 3, oy + 40], fill=tile)
    for cx in (ox + 18, ox + 42):
        canvas.ellipse([cx - 4, oy + 44, cx + 4, oy + 52], fill=(255, 255, 255))
    canvas.line([ox + 4, oy + 54, ox + 56, oy + 54], fill=(255, 255, 255), width=2)


def paint_chat(canvas: ImageDraw.ImageDraw, ox: int, oy: int, tile: tuple) -> None:
    """Two overlapping speech bubbles, the front one carrying three lines."""
    # Rear bubble: outline only, so it reads as a second bubble behind.
    canvas.rounded_rectangle(
        [ox + 26, oy + 8, ox + 54, oy + 30], radius=6, outline=(255, 255, 255), width=3
    )
    # Front bubble: solid white with a little tail.
    canvas.rounded_rectangle(
        [ox + 6, oy + 24, ox + 38, oy + 50], radius=6, fill=(255, 255, 255)
    )
    canvas.polygon(
        [(ox + 12, oy + 48), (ox + 12, oy + 56), (ox + 20, oy + 48)],
        fill=(255, 255, 255),
    )
    # Three text strokes inside the front bubble, in the tile colour.
    for i, y in enumerate((oy + 30, oy + 36, oy + 42)):
        end = ox + 32 if i < 2 else ox + 26
        canvas.line([ox + 12, y, end, y], fill=tile, width=2)


def paint_medal(canvas: ImageDraw.ImageDraw, ox: int, oy: int, tile: tuple) -> None:
    """A prize medal: two ribbon straps over a disc with a star."""
    canvas.polygon(
        [(ox + 18, oy + 4), (ox + 26, oy + 4), (ox + 22, oy + 20), (ox + 14, oy + 20)],
        fill=(255, 255, 255),
    )
    canvas.polygon(
        [(ox + 34, oy + 4), (ox + 42, oy + 4), (ox + 46, oy + 20), (ox + 38, oy + 20)],
        fill=(255, 255, 255),
    )
    canvas.ellipse([ox + 14, oy + 20, ox + 46, oy + 52], fill=(255, 255, 255))
    # Five-pointed star, computed from the disc centre.
    centre_x, centre_y = ox + 30, oy + 36
    points = []
    for step in range(10):
        radius = 11 if step % 2 == 0 else 4.5
        angle = -math.pi / 2 + step * math.pi / 5
        points.append(
            (
                centre_x + radius * math.cos(angle),
                centre_y + radius * math.sin(angle),
            )
        )
    canvas.polygon(points, fill=tile)


def paint_cross(canvas: ImageDraw.ImageDraw, ox: int, oy: int, tile: tuple) -> None:
    """Hospital cross: a bold white plus sign."""
    canvas.rectangle([ox + 24, oy + 6, ox + 36, oy + 54], fill=(255, 255, 255))
    canvas.rectangle([ox + 6, oy + 24, ox + 54, oy + 36], fill=(255, 255, 255))


def paint_rain(canvas: ImageDraw.ImageDraw, ox: int, oy: int, tile: tuple) -> None:
    """A rain cloud: three merged puffs above three slanted drops."""
    for cx, cy, r in ((ox + 18, oy + 22, 10), (ox + 30, oy + 16, 12), (ox + 42, oy + 22, 10)):
        canvas.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255))
    canvas.rectangle([ox + 10, oy + 22, ox + 50, oy + 32], fill=(255, 255, 255))
    # Drops slant down-left; each drop is anchored to the cloud, never to
    # absolute page coordinates.
    for i in range(3):
        drop_x = ox + 18 + i * 11
        canvas.line(
            [(drop_x, oy + 40), (drop_x - 4, oy + 52)],
            fill=(255, 255, 255),
            width=3,
        )


def paint_thermo(canvas: ImageDraw.ImageDraw, ox: int, oy: int, tile: tuple) -> None:
    """A thermometer: stem and bulb in white, fill and ticks in tile colour."""
    canvas.rounded_rectangle(
        [ox + 24, oy + 6, ox + 36, oy + 38], radius=6, fill=(255, 255, 255)
    )
    canvas.ellipse([ox + 17, oy + 33, ox + 43, oy + 59], fill=(255, 255, 255))
    # Inner fill: a column up the stem and a dot in the bulb.
    canvas.rectangle([ox + 27, oy + 14, ox + 33, oy + 38], fill=tile)
    canvas.ellipse([ox + 23, oy + 39, ox + 37, oy + 53], fill=tile)
    # Three tick marks just right of the stem, in white so they read
    # against the orange tile; spaced from the stem top.
    for i in range(3):
        tick_y = oy + 12 + i * 8
        canvas.line(
            [(ox + 38, tick_y), (ox + 45, tick_y)], fill=(255, 255, 255), width=2
        )


GLYPH_PAINTERS = {
    "train": paint_train,
    "chat": paint_chat,
    "medal": paint_medal,
    "cross": paint_cross,
    "rain": paint_rain,
    "thermo": paint_thermo,
}


# ---------------------------------------------------------------------------
# Page sections
# ---------------------------------------------------------------------------

def paint_masthead(canvas: ImageDraw.ImageDraw) -> None:
    """Kicker, big date, subline, then a red rule over a black rule."""
    kicker_face = pick_typeface(24, heavy=True)
    date_face = pick_typeface(76, heavy=True)
    subline_face = pick_typeface(25)

    canvas.text(
        (centred_x(canvas, MASTHEAD_KICKER, kicker_face), 30),
        MASTHEAD_KICKER,
        font=kicker_face,
        fill=FADED_SHADE,
    )
    canvas.text(
        (centred_x(canvas, MASTHEAD_DATE, date_face), 58),
        MASTHEAD_DATE,
        font=date_face,
        fill=INK_SHADE,
    )
    canvas.text(
        (centred_x(canvas, MASTHEAD_SUBLINE, subline_face), 152),
        MASTHEAD_SUBLINE,
        font=subline_face,
        fill=FADED_SHADE,
    )
    canvas.line(
        [FRAME, 194, SHEET_WIDTH - FRAME, 194], fill=RULE_RED, width=4
    )
    canvas.line(
        [FRAME, 202, SHEET_WIDTH - FRAME, 202], fill=INK_SHADE, width=2
    )


def paint_card(
    canvas: ImageDraw.ImageDraw, story: dict, left: int, top: int
) -> None:
    """One story card: tile + region tag on top, headline, then summary."""
    right = left + CARD_WIDTH
    bottom = top + CARD_HEIGHT
    canvas.rectangle(
        [left, top, right, bottom], outline=CARD_LINE_SHADE, width=2
    )

    tile = story["tile"]
    canvas.rectangle(
        [left + CARD_PAD, top + CARD_PAD,
         left + CARD_PAD + TILE_EDGE, top + CARD_PAD + TILE_EDGE],
        fill=tile,
    )
    GLYPH_PAINTERS[story["glyph"]](
        canvas, left + CARD_PAD, top + CARD_PAD, tile
    )

    tag_face = pick_typeface(20, heavy=True)
    tag = story["region"]
    tag_width = canvas.textlength(tag, font=tag_face)
    canvas.text(
        (right - CARD_PAD - tag_width, top + CARD_PAD + 18),
        tag,
        font=tag_face,
        fill=tile,
    )

    text_width = CARD_WIDTH - 2 * CARD_PAD
    headline_face = pick_typeface(HEADLINE_PT, heavy=True)
    body_face = pick_typeface(BODY_PT)

    headline_lines = fold_text(story["headline"], headline_face, text_width)
    body_lines = fold_text(story["summary"], body_face, text_width)

    # Guard against truncation: nothing may spill past three lines, and the
    # whole text block must end above the card's bottom padding.
    assert len(headline_lines) <= 3, f"headline too long: {story['headline']!r}"
    assert len(body_lines) <= 3, f"summary too long: {story['summary']!r}"

    cursor_y = top + CARD_PAD + TILE_EDGE + 14
    for line in headline_lines:
        canvas.text((left + CARD_PAD, cursor_y), line, font=headline_face, fill=INK_SHADE)
        cursor_y += HEADLINE_LEADING
    cursor_y += 8
    for line in body_lines:
        canvas.text((left + CARD_PAD, cursor_y), line, font=body_face, fill=INK_SHADE)
        cursor_y += BODY_LEADING
    assert cursor_y <= bottom - CARD_PAD, f"text overflows card: {story['region']}"


def paint_also_strip(canvas: ImageDraw.ImageDraw) -> None:
    """The 'also in the news' strip below the grid."""
    strip_top = GRID_TOP + 2 * CARD_HEIGHT + GUTTER + 28
    heading_face = pick_typeface(21, heavy=True)
    strip_face = pick_typeface(19)
    canvas.text(
        (FRAME, strip_top), ALSO_HEADING, font=heading_face, fill=RULE_RED
    )
    joined = "  \u2022  ".join(ALSO_ITEMS)
    strip_lines = fold_text(
        joined, strip_face, SHEET_WIDTH - 2 * FRAME
    )
    assert len(strip_lines) <= 2, "also strip wraps past two lines"
    cursor_y = strip_top + 30
    for line in strip_lines:
        canvas.text((FRAME, cursor_y), line, font=strip_face, fill=INK_SHADE)
        cursor_y += 24


def paint_colophon(canvas: ImageDraw.ImageDraw) -> None:
    """Small centred credit line near the bottom of the sheet."""
    face = pick_typeface(18)
    canvas.text(
        (centred_x(canvas, COLOPHON, face), SHEET_HEIGHT - 52),
        COLOPHON,
        font=face,
        fill=FADED_SHADE,
    )


def build_sheet() -> Image.Image:
    """Compose the whole front page and return it as a Pillow image."""
    sheet = Image.new("RGB", (SHEET_WIDTH, SHEET_HEIGHT), PAPER_SHADE)
    canvas = ImageDraw.Draw(sheet)
    paint_masthead(canvas)
    for index, story in enumerate(DAY_STORIES):
        column = index % 3
        row = index // 3
        left = FRAME + column * (CARD_WIDTH + GUTTER)
        top = GRID_TOP + row * ROW_STEP
        paint_card(canvas, story, left, top)
    paint_also_strip(canvas)
    paint_colophon(canvas)
    return sheet


def main() -> None:
    """Write entry.png next to this script and report its digest."""
    sheet = build_sheet()
    target = Path(__file__).resolve().parent / "entry.png"
    sheet.save(target, format="PNG")
    blob = target.read_bytes()
    digest = hashlib.sha256(blob).hexdigest()
    print(f"wrote {target} ({sheet.size[0]}x{sheet.size[1]}, {len(blob)} bytes)")
    print(f"sha256: {digest}")


if __name__ == "__main__":
    main()
