"""Render a PELIRU "common mistake" reel (1080x1920, 30 fps, MP4, silent AAC track).

Usage:
  python3 tools/reel_mistake.py posts/<id>/spec.json            # full render -> reel.mp4
  python3 tools/reel_mistake.py posts/<id>/spec.json --stills   # key frames only -> still-*.jpg

Spec:
{
  "hook": "Do you say this?",
  "wrong": "I am not know.",
  "right": "I don't know.",
  "rule": "With know, like, want, have... use don't / doesn't.",
  "rule_note": "Not: am not / is not",
  "az": "...", "tr": "...", "ru": "...",
  "cta_title": "Speak. Make mistakes. Learn.",
  "cta_button": "Practise speaking with PELIRU",
  "cta_note": "Coming soon on Google Play"
}
Scenes (seconds): hook+wrong 4.0 | right 3.5 | rule 4.5 | CTA 3.0
Content stays between y=250 and y=1500 (Instagram covers the top and bottom with its buttons).
"""
import json
import os
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brand import *  # noqa: E402,F403

W, H, FPS = 1080, 1920, 30
PAD = 90
RED = (220, 38, 38)
RED_SOFT = (254, 226, 226)
GREEN = (22, 163, 74)
GREEN_SOFT = (220, 252, 231)


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def pill(d, xy, text, fnt, fg, bg, pad_x=30, pad_y=16, center_w=None):
    x, y = xy
    tw = d.textlength(text, font=fnt)
    if center_w:
        x = (center_w - tw - 2 * pad_x) / 2
    box = (x, y, x + tw + pad_x * 2, y + fnt.size + pad_y * 2)
    d.rounded_rectangle(box, (box[3] - box[1]) // 2, fill=bg)
    d.text((x + pad_x, y + pad_y - fnt.size * 0.08), text, font=fnt, fill=fg)
    return box


def sentence_card(text, kind, width=W - 2 * PAD):
    """A card with a ✗ or ✓ badge and the sentence. Returns an RGBA image."""
    f = font("Bold", 78, True)
    scratch = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    lines = wrap(scratch, text, f, width - 220)
    h = 90 + len(lines) * int(f.size * 1.15) + 40
    im = Image.new("RGBA", (width + 40, h + 40), (0, 0, 0, 0))
    soft, strong = (RED_SOFT, RED) if kind == "wrong" else (GREEN_SOFT, GREEN)
    card(im, (20, 10, width + 20, h + 10), radius=44, fill=WHITE, outline=strong)
    d = ImageDraw.Draw(im)
    cx, cy = 20 + 90, 10 + h // 2
    d.ellipse((cx - 50, cy - 50, cx + 50, cy + 50), fill=soft)
    if kind == "wrong":
        d.line((cx - 20, cy - 20, cx + 20, cy + 20), fill=strong, width=11)
        d.line((cx - 20, cy + 20, cx + 20, cy - 20), fill=strong, width=11)
    else:
        d.line((cx - 24, cy + 2, cx - 6, cy + 20), fill=strong, width=11)
        d.line((cx - 6, cy + 20, cx + 26, cy - 18), fill=strong, width=11)
    text_block(d, (20 + 180, 10 + 55), lines, f, INK, 1.15)
    return im, lines, f


class Reel:
    def __init__(self, spec):
        self.s = spec
        self.wrong_card, self.wrong_lines, self.wrong_font = sentence_card(spec["wrong"], "wrong")
        self.right_card, _, _ = sentence_card(spec["right"], "right")
        self.bg_peach = gradient((W, H), PEACH_TOP, PEACH_BOTTOM).convert("RGBA")
        self.bg_teal = gradient((W, H), TEAL, TEAL_DARK).convert("RGBA")
        self.m_confused = mascot("confused", 380)
        self.m_happy = mascot("happy", 300)
        self.m_proud = mascot("proud", 440)

    # ---- shared header ------------------------------------------------------
    def header(self, im, label, color=TEAL):
        d = ImageDraw.Draw(im)
        pill(d, (0, 260), label, font("Bold", 34), WHITE, color, center_w=W)

    def place(self, im, item, x, y, alpha=1.0):
        if alpha <= 0:
            return
        if alpha < 1:
            item = item.copy()
            a = item.split()[-1].point(lambda v: int(v * alpha))
            item.putalpha(a)
        im.alpha_composite(item, (int(x), int(y)))

    # ---- scene 1: hook + wrong sentence, struck through ----------------------
    def scene1(self, t):
        im = self.bg_peach.copy()
        self.header(im, "COMMON MISTAKE", CORAL)
        d = ImageDraw.Draw(im)
        hf = font("Black", 96, True)
        a = ease(t / 0.5)
        hook = self.s["hook"]
        y = 420 + (1 - a) * 40
        tmp = Image.new("RGBA", (W, 160), (0, 0, 0, 0))
        ImageDraw.Draw(tmp).text(((W - d.textlength(hook, font=hf)) / 2, 0), hook, font=hf, fill=INK)
        self.place(im, tmp, 0, y, a)
        # wrong card slides up at 0.6s
        b = ease((t - 0.6) / 0.5)
        cy = 640 + (1 - b) * 80
        self.place(im, self.wrong_card, PAD - 20, cy, b)
        # strike-through from 2.0s
        c = ease((t - 2.0) / 0.6)
        if c > 0:
            d = ImageDraw.Draw(im)
            lf = self.wrong_font
            for i, ln in enumerate(self.wrong_lines):
                lw = d.textlength(ln, font=lf)
                x0 = PAD + 180
                ly = cy + 10 + 55 + i * int(lf.size * 1.15) + lf.size * 0.66
                d.line((x0 - 8, ly, x0 - 8 + (lw + 16) * c, ly), fill=RED, width=10)
        # mascot
        e = ease((t - 1.0) / 0.6)
        self.place(im, self.m_confused, (W - 380) / 2, 1080 + (1 - e) * 60, e)
        return im

    # ---- scene 2: the right sentence -----------------------------------------
    def scene2(self, t):
        im = self.bg_peach.copy()
        self.header(im, "SAY IT LIKE THIS", TEAL)
        d = ImageDraw.Draw(im)
        # small faded wrong card at the top
        self.place(im, self.wrong_card.resize((int(self.wrong_card.width * 0.7), int(self.wrong_card.height * 0.7))),
                   (W - self.wrong_card.width * 0.7) / 2, 420, 0.45)
        a = ease(t / 0.5)
        scale = 0.9 + 0.1 * a
        rc = self.right_card.resize((int(self.right_card.width * scale), int(self.right_card.height * scale)))
        self.place(im, rc, (W - rc.width) / 2, 700 + (1 - a) * 50, a)
        b = ease((t - 0.7) / 0.5)
        self.place(im, self.m_happy, (W - 300) / 2, 1110 + (1 - b) * 50, b)
        return im

    # ---- scene 3: rule + translations ----------------------------------------
    def scene3(self, t):
        im = Image.new("RGBA", (W, H), BASE)
        self.header(im, "WHY?", TEAL)
        d = ImageDraw.Draw(im)
        a = ease(t / 0.5)
        rf = font("ExtraBold", 66, True)
        rule_lines = wrap(d, self.s["rule"], rf, W - 2 * PAD)
        layer = Image.new("RGBA", (W, 600), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        y = text_block(ld, (PAD, 0), rule_lines, rf, TEAL_DARK, 1.15, align="center", width=W - 2 * PAD)
        nf = font("SemiBold", 44)
        note = self.s.get("rule_note", "")
        ld.text(((W - ld.textlength(note, font=nf)) / 2, y + 16), note, font=nf, fill=RED)
        self.place(im, layer, 0, 400 + (1 - a) * 40, a)
        rule_bottom = 400 + y + 16 + nf.size
        # translations, one by one
        rows = [("AZ", self.s.get("az")), ("TR", self.s.get("tr")), ("RU", self.s.get("ru"))]
        rows = [r for r in rows if r[1]]
        tf = font("Medium", 40)
        top = rule_bottom + 90
        for i, (code, text) in enumerate(rows):
            b = ease((t - 0.8 - 0.45 * i) / 0.45)
            if b <= 0:
                continue
            lines = wrap(d, text, tf, W - 2 * PAD - 190)
            h = 44 + len(lines) * int(tf.size * 1.25)
            row = Image.new("RGBA", (W, h + 40), (0, 0, 0, 0))
            card(row, (PAD, 10, W - PAD, 10 + h), radius=30)
            rd = ImageDraw.Draw(row)
            rd.rounded_rectangle((PAD + 30, 10 + h / 2 - 29, PAD + 126, 10 + h / 2 + 29), 29, fill=TEAL_SOFT)
            cf = font("Bold", 30)
            rd.text((PAD + 78 - rd.textlength(code, font=cf) / 2, 10 + h / 2 - 17), code, font=cf, fill=TEAL_DARK)
            text_block(rd, (PAD + 156, 10 + 22), lines, tf, INK, 1.25)
            self.place(im, row, (1 - b) * 60, top, b)
            top += h + 30
        return im

    # ---- scene 4: call to action ---------------------------------------------
    def scene4(self, t):
        im = self.bg_teal.copy()
        a = ease(t / 0.5)
        self.place(im, self.m_proud, (W - 440) / 2, 300 + (1 - a) * 40, a)
        layer = Image.new("RGBA", (W, 900), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        tf = fit_font(d, self.s["cta_title"], "Black", W - 2 * PAD, 104, 70, max_lines=2)
        y = text_block(d, (PAD, 0), wrap(d, self.s["cta_title"], tf, W - 2 * PAD), tf, WHITE, 1.1,
                       align="center", width=W - 2 * PAD)
        box = pill(d, (0, y + 50), self.s["cta_button"], font("Bold", 42), WHITE, CORAL, 44, 28, center_w=W)
        nf = font("SemiBold", 36)
        for i, ln in enumerate([self.s.get("cta_note", ""), HANDLE]):
            d.text(((W - d.textlength(ln, font=nf)) / 2, box[3] + 40 + i * 56), ln, font=nf, fill=(220, 243, 239))
        b = ease((t - 0.3) / 0.5)
        self.place(im, layer, 0, 820 + (1 - b) * 40, b)
        return im


SCENES = [("scene1", 4.0), ("scene2", 3.5), ("scene3", 4.5), ("scene4", 3.0)]


def render_scene(reel, name, seconds, out: Path):
    fn = getattr(reel, name)
    frames = int(round(seconds * FPS))
    tmp = out.with_name(out.stem + ".part.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", "-r", str(FPS), str(tmp)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    last = None
    for i in range(frames):
        t = i / FPS
        # most of each scene is a hold after the animations (all finish by ~2.6 s)
        if t > 2.8 and last is not None:
            p.stdin.write(last)
            continue
        frame = fn(t)
        # fade in from the scene's own background over the first 6 frames
        last = frame.convert("RGB").tobytes()
        p.stdin.write(last)
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit(f"ffmpeg failed on {name}")
    os.replace(tmp, out)


def main(spec_path, stills=False):
    spec_file = Path(spec_path)
    folder = spec_file.parent
    reel = Reel(json.loads(spec_file.read_text(encoding="utf-8")))
    if stills:
        for name, at in [("scene1", 3.0), ("scene2", 2.0), ("scene3", 3.0), ("scene4", 2.0)]:
            getattr(reel, name)(at).convert("RGB").save(folder / f"still-{name}.jpg", quality=90)
            print(folder / f"still-{name}.jpg")
        return
    parts = []
    for name, seconds in SCENES:
        out = folder / f".{name}.mp4"
        render_scene(reel, name, seconds, out)
        parts.append(out)
    listing = folder / ".concat.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in parts))
    joined = folder / ".joined.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-c", "copy", str(joined)], check=True)
    total = sum(s for _, s in SCENES)
    final_tmp = folder / "reel.part.mp4"
    # Background music: brand/music/ukulele-marimba-15s.m4a by default.
    # spec "music": false → silent; "music": "brand/music/<file>" → another track (looped if short).
    music = json.loads(spec_file.read_text(encoding="utf-8")).get("music", "brand/music/ukulele-marimba-15s.m4a")
    repo = Path(__file__).resolve().parent.parent
    music_path = (repo / music) if music else None
    if music_path and music_path.exists():
        audio_in = ["-stream_loop", "-1", "-i", str(music_path)]
        af = ["-af", f"atrim=0:{total},loudnorm=I=-17:TP=-1.5:LRA=11,afade=t=out:st={total - 1.2}:d=1.2",
              "-ar", "44100", "-b:a", "160k"]
    else:
        audio_in = ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
        af = ["-b:a", "64k"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(joined), *audio_in, "-t", str(total),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", *af,
                    "-movflags", "+faststart", str(final_tmp)], check=True)
    os.replace(final_tmp, folder / "reel.mp4")
    # cover image for the feed grid
    reel.scene2(2.0).convert("RGB").save(folder / "cover.jpg", quality=90)
    for p in parts + [listing, joined]:
        p.unlink(missing_ok=True)
    print(folder / "reel.mp4")


if __name__ == "__main__":
    main(sys.argv[1], stills="--stills" in sys.argv)
