"""Render a PELIRU phrase carousel (1080x1350 JPEGs) from a JSON spec.

Usage: python3 tools/carousel.py posts/<id>/spec.json
Writes posts/<id>/slide-01.jpg ... next to the spec.

Spec:
{
  "kicker": "Travel English",
  "title": "5 phrases for your first trip abroad",
  "items": [{"expression": "...", "meaning": "...", "example": "...",
             "az": "...", "tr": "...", "ru": "...",
             "highlight": "optional: the words to highlight in the example, if not the expression"}],
  "cta_title": "Now say them out loud.",
  "cta_text": "...",
  "cta_button": "Practise speaking with PELIRU",
  "cta_note": "Coming soon on Google Play"
}
"""
import json
import re
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brand import *  # noqa: E402,F403

W, H = 1080, 1350
PAD = 80


def pill(d, xy, text, fnt, fg, bg, pad_x=28, pad_y=14):
    x, y = xy
    tw = d.textlength(text, font=fnt)
    box = (x, y, x + tw + pad_x * 2, y + fnt.size + pad_y * 2)
    d.rounded_rectangle(box, (box[3] - box[1]) // 2, fill=bg)
    d.text((x + pad_x, y + pad_y - fnt.size * 0.08), text, font=fnt, fill=fg)
    return box


def cover(spec, total):
    im = gradient((W, H), PEACH_TOP, PEACH_BOTTOM).convert("RGBA")
    d = ImageDraw.Draw(im)
    pill(d, (PAD, 120), spec["kicker"].upper(), font("Bold", 30), WHITE, TEAL)
    tf = fit_font(d, spec["title"], "Black", W - 2 * PAD, 118, 72, max_lines=4)
    y = text_block(d, (PAD, 230), wrap(d, spec["title"], tf, W - 2 * PAD), tf, INK, 1.08)
    if spec.get("subtitle"):
        sf = font("SemiBold", 42)
        text_block(d, (PAD, y + 24), wrap(d, spec["subtitle"], sf, W - 2 * PAD), sf, MUTED, 1.25)
    paste_shadowed(im, mascot("happy", 470), (W - 470 - 40, H - 470 - 150))
    pill(d, (PAD, H - 250), "Swipe  →", font("Bold", 36), WHITE, CORAL)
    footer(im, page=f"1/{total}")
    return im


def highlight_parts(example: str, expression: str):
    """Split the example into (text, highlighted) parts around the expression or its words."""
    m = re.search(re.escape(expression), example, re.IGNORECASE)
    if m:
        return [(example[: m.start()], False), (example[m.start(): m.end()], True), (example[m.end():], False)]
    # Changed forms ("booked a ticket", "checked in"): match the expression's words in order,
    # long words by their first 4 letters, short words ("in", "a") only right after a match.
    words = expression.lower().split()

    def matches(core, j):
        w = words[j]
        return core.startswith(w[:4]) if len(w) >= 3 else core == w

    parts, j, prev = [], 0, False
    for word in example.split(" "):
        core = re.sub(r"[^\w']", "", word).lower()
        hit = False
        # "pack a suitcase" → "pack my suitcase": skip a short word the example changed
        if j + 1 < len(words) and len(words[j]) < 3 and not matches(core, j) and matches(core, j + 1):
            j += 1
        if j < len(words) and matches(core, j) and (len(words[j]) >= 3 or prev):
            hit, j = True, j + 1
        elif matches(core, 0) and len(words[0]) >= 3:
            hit, j = True, 1
        parts.append((word + " ", hit))
        prev = hit
    return parts


def phrase_body(im, item, y):
    """Draw expression, meaning, example and translations from y; return the bottom y."""
    d = ImageDraw.Draw(im)
    ef = fit_font(d, item["expression"], "ExtraBold", W - 2 * PAD, 136, 76, max_lines=2)
    y = text_block(d, (PAD, y), wrap(d, item["expression"], ef, W - 2 * PAD), ef, TEAL_DARK, 1.05)
    mf = font("Medium", 44)
    y = text_block(d, (PAD, y + 14), wrap(d, item["meaning"], mf, W - 2 * PAD), mf, MUTED, 1.25)
    # example card, sized to its text
    y += 44
    ex_font, ex_bold = font("Medium", 46), font("Bold", 46)
    scratch = ImageDraw.Draw(Image.new("RGB", (W, 400)))
    ex_bottom = rich_line(scratch, (0, 0), highlight_parts(item["example"], item.get("highlight", item["expression"])),
                          ex_font, ex_bold, W - 2 * PAD - 88)
    card_h = 84 + ex_bottom + 26
    card(im, (PAD, y, W - PAD, y + card_h))
    d = ImageDraw.Draw(im)
    d.text((PAD + 44, y + 32), "EXAMPLE", font=font("Bold", 26), fill=MUTED)
    rich_line(d, (PAD + 44, y + 80), highlight_parts(item["example"], item.get("highlight", item["expression"])),
              ex_font, ex_bold, W - 2 * PAD - 88)
    # translations
    y += card_h + 36
    rows = [r for r in (("AZ", item.get("az")), ("TR", item.get("tr")), ("RU", item.get("ru"))) if r[1]]
    row_h = 94
    card(im, (PAD, y, W - PAD, y + 44 + row_h * len(rows)))
    d = ImageDraw.Draw(im)
    tf, cf = font("SemiBold", 44), font("Bold", 30)
    for i, (code, text) in enumerate(rows):
        ry = y + 32 + row_h * i
        d.rounded_rectangle((PAD + 40, ry, PAD + 136, ry + 58), 29, fill=TEAL_SOFT)
        d.text((PAD + 88 - d.textlength(code, font=cf) / 2, ry + 12), code, font=cf, fill=TEAL_DARK)
        d.text((PAD + 164, ry + 3), text, font=tf, fill=INK)
    return y + 44 + row_h * len(rows)


def phrase_slide(spec, item, n, total):
    im = Image.new("RGBA", (W, H), BASE)
    d = ImageDraw.Draw(im)
    d.ellipse((PAD, 110, PAD + 84, 194), fill=TEAL)
    num = str(n)
    nf = font("Black", 44, True)
    d.text((PAD + 42 - d.textlength(num, font=nf) / 2, 122), num, font=nf, fill=WHITE)
    d.text((PAD + 112, 130), spec["kicker"].upper(), font=font("Bold", 30), fill=TEAL)
    # measure, then centre the body between the header (y=194) and the footer (y=H-120)
    height = phrase_body(Image.new("RGBA", (W, H * 2)), item, 0)
    top, bottom = 194, H - 120
    phrase_body(im, item, top + max(40, (bottom - top - height) // 2))
    footer(im, page=f"{n + 1}/{total}")
    return im


def cta_slide(spec, total):
    im = gradient((W, H), TEAL, TEAL_DARK).convert("RGBA")
    d = ImageDraw.Draw(im)
    paste_shadowed(im, mascot("proud", 420), ((W - 420) // 2, 110), alpha=90)
    tf = fit_font(d, spec["cta_title"], "Black", W - 2 * PAD, 96, 64, max_lines=2)
    y = text_block(d, (PAD, 590), wrap(d, spec["cta_title"], tf, W - 2 * PAD), tf, WHITE, 1.08,
                   align="center", width=W - 2 * PAD)
    bf = font("Medium", 40)
    y = text_block(d, (PAD, y + 40), wrap(d, spec["cta_text"], bf, W - 2 * PAD - 40), bf, (220, 243, 239), 1.3,
                   align="center", width=W - 2 * PAD)
    btn_font = font("Bold", 38)
    bw = d.textlength(spec["cta_button"], font=btn_font) + 80
    pill(d, ((W - bw) // 2, y + 40), spec["cta_button"], btn_font, WHITE, CORAL, pad_x=40, pad_y=24)
    nf = font("SemiBold", 32)
    note = spec.get("cta_note", "")
    d.text(((W - d.textlength(note, font=nf)) / 2, y + 170), note, font=nf, fill=(220, 243, 239))
    footer(im, color=WHITE, page=f"{total}/{total}")
    return im


def main(spec_path: str):
    spec_file = Path(spec_path)
    spec = json.loads(spec_file.read_text(encoding="utf-8"))
    total = len(spec["items"]) + 2
    slides = [cover(spec, total)]
    slides += [phrase_slide(spec, item, i + 1, total) for i, item in enumerate(spec["items"])]
    slides.append(cta_slide(spec, total))
    for i, s in enumerate(slides, 1):
        out = spec_file.parent / f"slide-{i:02d}.jpg"
        s.convert("RGB").save(out, quality=92, optimize=True)
        print(out)


if __name__ == "__main__":
    main(sys.argv[1])
