"""Render a PELIRU message carousel ("Why PELIRU" / motivation): big statement slides, 1080x1350.

Usage: python3 tools/carousel_message.py posts/<id>/spec.json  → slide-01.jpg …

Spec:
{
  "kicker": "Why PELIRU",
  "slides": [
    {"text": "You've studied English for years.", "sub": "But you still struggle to speak?", "mood": "confused"},
    {"text": "You know grammar. You know words.", "sub": "But something is missing."},
    {"text": "**Speaking practice.**", "sub": "Knowledge alone isn't enough.", "style": "teal"}
  ],
  "cta_title": "Don't just know English. Use it.",
  "cta_text": "...", "cta_button": "Practise speaking with PELIRU", "cta_note": "Coming soon on Google Play"
}
- Wrap a word in **double stars** to colour it coral (white on teal slides).
- style: "peach" (default for slide 1), "light" (default after), "teal" (strong statement).
- mood: a mascot on the slide (happy, thinking, confused, proud, delighted, speaking); leave it out for text only.
"""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brand import *  # noqa: E402,F403
from carousel import cta_slide, pill  # noqa: E402

W, H = 1080, 1350
PAD = 90


def parse_marked(text):
    """'**Speaking** practice' -> [('Speaking', True), ('practice', False)] word by word."""
    words, hl = [], False
    for part in text.split("**"):
        for i, w in enumerate(part.split()):
            # "**practice**, they" → keep the comma on "practice" (no space before it)
            if i == 0 and words and not part[:1].isspace() and not w[0].isalnum():
                words[-1] = (words[-1][0] + w, words[-1][1])
                continue
            words.append((w, hl))
        hl = not hl
    return words


def wrap_marked(draw, words, fnt, width):
    lines, line, lw = [], [], 0
    space = draw.textlength(" ", font=fnt)
    for w, hl in words:
        ww = draw.textlength(w, font=fnt)
        if line and lw + space + ww > width:
            lines.append(line)
            line, lw = [], 0
        lw += (space if line else 0) + ww
        line.append((w, hl))
    if line:
        lines.append(line)
    return lines


def draw_marked_lines(draw, lines, fnt, y, color, hl_color, align="left", gap=1.1):
    space = draw.textlength(" ", font=fnt)
    for line in lines:
        width = sum(draw.textlength(w, font=fnt) for w, _ in line) + space * (len(line) - 1)
        x = PAD if align == "left" else (W - width) / 2
        for w, hl in line:
            draw.text((x, y), w, font=fnt, fill=hl_color if hl else color)
            x += draw.textlength(w, font=fnt) + space
        y += int(fnt.size * gap)
    return y


def statement_slide(spec, slide, n, total):
    style = slide.get("style") or ("peach" if n == 1 else "light")
    if style == "teal":
        im = gradient((W, H), TEAL, TEAL_DARK).convert("RGBA")
        ink, sub_ink, hl, kicker_bg, kicker_fg, foot = WHITE, (220, 243, 239), CORAL_SOFT, WHITE, TEAL_DARK, WHITE
    elif style == "peach":
        im = gradient((W, H), PEACH_TOP, PEACH_BOTTOM).convert("RGBA")
        ink, sub_ink, hl, kicker_bg, kicker_fg, foot = INK, MUTED, CORAL_DARK, TEAL, WHITE, MUTED
    else:
        im = Image.new("RGBA", (W, H), BASE)
        ink, sub_ink, hl, kicker_bg, kicker_fg, foot = INK, MUTED, CORAL_DARK, TEAL, WHITE, MUTED
    d = ImageDraw.Draw(im)
    pill(d, (PAD, 110), spec["kicker"].upper(), font("Bold", 30), kicker_fg, kicker_bg)

    mood = slide.get("mood")
    m_size = 380 if mood else 0
    words = parse_marked(slide["text"])
    # largest size whose text fits in 5 lines
    size = 112
    while size > 64:
        f = font("Black", size, True)
        lines = wrap_marked(d, words, f, W - 2 * PAD)
        if len(lines) <= (4 if mood else 5):
            break
        size -= 6
    f = font("Black", size, True)
    lines = wrap_marked(d, words, f, W - 2 * PAD)
    sf = font("SemiBold", 46)
    sub_lines = wrap(d, slide.get("sub", ""), sf, W - 2 * PAD) if slide.get("sub") else []
    block = len(lines) * int(size * 1.1) + (30 + len(sub_lines) * int(46 * 1.3) if sub_lines else 0)
    top, bottom = 220, H - 140 - (m_size + 20 if mood else 0)
    y = top + max(0, (bottom - top - block) // 2)
    y = draw_marked_lines(d, lines, f, y, ink, hl)
    if sub_lines:
        text_block(d, (PAD, y + 30), sub_lines, sf, sub_ink, 1.3)
    if mood:
        paste_shadowed(im, mascot(mood, m_size), (W - m_size - 50, H - m_size - 130), alpha=50)
    footer(im, color=foot, page=f"{n}/{total}")
    return im


def main(spec_path):
    spec_file = Path(spec_path)
    spec = json.loads(spec_file.read_text(encoding="utf-8"))
    total = len(spec["slides"]) + 1
    slides = [statement_slide(spec, s, i + 1, total) for i, s in enumerate(spec["slides"])]
    slides.append(cta_slide(spec, total))
    for i, s in enumerate(slides, 1):
        out = spec_file.parent / f"slide-{i:02d}.jpg"
        s.convert("RGB").save(out, quality=92, optimize=True)
        print(out)


if __name__ == "__main__":
    main(sys.argv[1])
