"""PELIRU social media look: colours, fonts and drawing helpers (Pillow)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
BRAND = ROOT / "brand"
FONTS = Path("/usr/share/fonts/opentype/inter")

# Same tokens as the app (src/theme/peliru.ts)
INK = (27, 36, 72)
MUTED = (86, 96, 121)
WHITE = (255, 255, 255)
BASE = (233, 241, 251)
BORDER = (213, 223, 238)
TEAL = (19, 122, 111)
TEAL_DARK = (14, 95, 86)
TEAL_SOFT = (221, 243, 239)
CORAL = (255, 122, 89)
CORAL_DARK = (194, 65, 12)
CORAL_SOFT = (255, 228, 218)
PEACH_TOP = (255, 244, 232)
PEACH_BOTTOM = (255, 226, 206)

HANDLE = "@peliruapp"


def font(weight: str, size: int, display: bool = False) -> ImageFont.FreeTypeFont:
    name = f"{'InterDisplay' if display else 'Inter'}-{weight}.otf"
    return ImageFont.truetype(str(FONTS / name), size)


def gradient(size, top, bottom) -> Image.Image:
    w, h = size
    im = Image.new("RGB", size, top)
    px = ImageDraw.Draw(im)
    for y in range(h):
        t = y / max(1, h - 1)
        px.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return im


def mascot(mood: str, size: int) -> Image.Image:
    im = Image.open(BRAND / f"peliru-{mood}.png").convert("RGBA")
    return im.resize((size, size), Image.LANCZOS)


def paste_shadowed(canvas: Image.Image, item: Image.Image, xy, blur=18, offset=10, alpha=60):
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    mask = item.split()[-1].point(lambda a: a * alpha // 255)
    shadow.paste((40, 70, 130, 255), (xy[0], xy[1] + offset), mask)
    shadow = shadow.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(shadow)
    canvas.alpha_composite(item, xy)


def card(canvas: Image.Image, box, radius=36, fill=WHITE, shadow=True, outline=None):
    x0, y0, x1, y1 = box
    if shadow:
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 10, x1, y1 + 10), radius, fill=(40, 70, 130, 38))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    ImageDraw.Draw(canvas).rounded_rectangle(box, radius, fill=fill, outline=outline, width=3 if outline else 0)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_width: int) -> list[str]:
    lines, line = [], ""
    for word in [w for w in text.split(" ") if w]:  # keep non-breaking spaces together
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=fnt) <= max_width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def fit_font(draw, text, weight, max_width, start, minimum, display=True, max_lines=1):
    """Largest font size (down to minimum) whose wrapped text fits in max_lines."""
    size = start
    while size > minimum:
        f = font(weight, size, display)
        if len(wrap(draw, text, f, max_width)) <= max_lines:
            return f
        size -= 4
    return font(weight, minimum, display)


def text_block(draw, xy, lines, fnt, fill, line_gap=1.18, align="left", width=None):
    x, y = xy
    step = int(fnt.size * line_gap)
    for ln in lines:
        lx = x
        if align == "center" and width:
            lx = x + (width - draw.textlength(ln, font=fnt)) / 2
        draw.text((lx, y), ln, font=fnt, fill=fill)
        y += step
    return y


def rich_line(draw, xy, parts, fnt_regular, fnt_bold, max_width):
    """Draw text where parts = [(text, highlighted)], wrapping by words. Highlight = bold coral."""
    x0, y = xy
    x = x0
    step = int(fnt_regular.size * 1.3)
    for text, hl in parts:
        f = fnt_bold if hl else fnt_regular
        color = CORAL_DARK if hl else INK
        for i, word in enumerate(text.split(" ")):
            if word == "":
                continue
            token = word + " "
            if word[0] in ".,!?;:" and x > x0:
                x -= draw.textlength(" ", font=f)  # no space before punctuation
            w = draw.textlength(token, font=f)
            if x + w - draw.textlength(" ", font=f) > x0 + max_width and x > x0:
                x, y = x0, y + step
            draw.text((x, y), token, font=f, fill=color)
            x += w
    return y + step


def footer(canvas, color=MUTED, y=None, page=None):
    d = ImageDraw.Draw(canvas)
    w, h = canvas.size
    y = y or h - 86
    f = font("SemiBold", 30)
    icon = Image.open(BRAND / "peliru-icon.png").convert("RGBA").resize((48, 48), Image.LANCZOS)
    m = Image.new("L", icon.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, 47, 47), 12, fill=255)
    canvas.paste(icon, (72, y - 6), m)
    d.text((136, y + 2), "PELIRU", font=font("Bold", 30), fill=color)
    hw = d.textlength(HANDLE, font=f)
    if page:
        d.text((w - 72 - d.textlength(page, font=f), y + 2), page, font=f, fill=color)
    else:
        d.text((w - 72 - hw, y + 2), HANDLE, font=f, fill=color)
