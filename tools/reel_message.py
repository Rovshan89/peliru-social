"""Render a PELIRU message reel ("Why PELIRU", speaking helpers): text cards + optional voice-over.

Usage:
  python3 tools/reel_message.py posts/<id>/spec.json            # reel.mp4 + cover.jpg
  python3 tools/reel_message.py posts/<id>/spec.json --stills   # still-NN.jpg, one per card

Spec:
{
  "kicker": "Why PELIRU",
  "voice": "nova",                      # optional; see tools/voice.py and VOICE.md
  "cards": [
    {"text": "Can you learn to **drive** by reading a book?", "mood": "thinking", "say": "Can you learn to drive by reading a book?"},
    {"text": "No. You learn by **driving.**", "style": "teal", "say": "No. You learn by driving."},
    {"text": "Speaking is the same.", "sub": "It grows when you use it.", "say": "Speaking is the same. It grows when you use it."}
  ],
  "cta_title": "Don't just know English. Use it.",
  "cta_button": "Practise speaking with PELIRU",
  "cta_note": "Coming soon on Google Play",
  "cta_say": "Practise speaking with PELIRU. Coming soon on Google Play."
}
- "say" = the voice line for that card. Voice files live in posts/<id>/voice/card-NN.mp3 and
  voice/cta.mp3 (made by the GitHub Action, see VOICE.md). Without them the reel is silent.
- A card lasts as long as its voice line + 0.7 s (at least 2.6 s; "seconds" overrides).
- **word** = coral highlight. style: "peach" | "light" | "teal". mood: mascot under the text.
Content stays between y=250 and y=1500 (Instagram's buttons cover the rest).
"""
import json
import os
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brand import *  # noqa: E402,F403
from carousel_message import parse_marked, wrap_marked  # noqa: E402
from reel_mistake import ease, pill  # noqa: E402

W, H, FPS = 1080, 1920, 30
PAD = 90
MIN_CARD, TAIL = 2.6, 0.7


def audio_seconds(path: Path) -> float:
    if not path.exists():
        return 0.0
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 0.0


class MessageReel:
    def __init__(self, spec, folder: Path):
        self.s, self.folder = spec, folder
        self.bgs = {
            "peach": gradient((W, H), PEACH_TOP, PEACH_BOTTOM).convert("RGBA"),
            "light": Image.new("RGBA", (W, H), BASE),
            "teal": gradient((W, H), TEAL, TEAL_DARK).convert("RGBA"),
        }
        self.mascots = {}

    def m(self, mood, size):
        key = (mood, size)
        if key not in self.mascots:
            self.mascots[key] = mascot(mood, size)
        return self.mascots[key]

    def place(self, im, item, x, y, alpha):
        if alpha <= 0:
            return
        if alpha < 1:
            item = item.copy()
            item.putalpha(item.split()[-1].point(lambda v: int(v * alpha)))
        im.alpha_composite(item, (int(x), int(y)))

    def card(self, card, n, t):
        style = card.get("style") or ("peach" if n == 0 else "light")
        im = self.bgs[style].copy()
        teal = style == "teal"
        ink, sub_ink, hl = (WHITE, (220, 243, 239), CORAL_SOFT) if teal else (INK, MUTED, CORAL_DARK)
        d = ImageDraw.Draw(im)
        pill(d, (0, 270), self.s.get("kicker", "PELIRU").upper(), font("Bold", 34),
             TEAL_DARK if teal else WHITE, WHITE if teal else TEAL, center_w=W)
        words = parse_marked(card["text"])
        mood = card.get("mood")
        size = 104
        while size > 64:
            f = font("Black", size, True)
            lines = wrap_marked(d, words, f, W - 2 * PAD)
            if len(lines) <= (4 if mood else 6):
                break
            size -= 6
        f = font("Black", size, True)
        lines = wrap_marked(d, words, f, W - 2 * PAD)
        sf = font("SemiBold", 50)
        sub_lines = wrap(d, card.get("sub", ""), sf, W - 2 * PAD) if card.get("sub") else []
        step = int(size * 1.12)
        block = len(lines) * step + (36 + len(sub_lines) * int(50 * 1.3) if sub_lines else 0)
        m_size = 400 if mood else 0
        top, bottom = 400, 1500 - (m_size + 30 if mood else 0)
        y = top + max(0, (bottom - top - block) // 2)
        space = d.textlength(" ", font=f)
        for i, line in enumerate(lines):
            a = ease((t - 0.15 - 0.28 * i) / 0.4)
            if a <= 0:
                y += step
                continue
            layer = Image.new("RGBA", (W, step + 20), (0, 0, 0, 0))
            ld = ImageDraw.Draw(layer)
            width = sum(ld.textlength(w, font=f) for w, _ in line) + space * (len(line) - 1)
            x = (W - width) / 2
            for w, h_ in line:
                ld.text((x, 0), w, font=f, fill=hl if h_ else ink)
                x += ld.textlength(w, font=f) + space
            self.place(im, layer, 0, y + (1 - a) * 30, a)
            y += step
        if sub_lines:
            a = ease((t - 0.25 - 0.28 * len(lines)) / 0.45)
            layer = Image.new("RGBA", (W, len(sub_lines) * 70 + 20), (0, 0, 0, 0))
            text_block(ImageDraw.Draw(layer), (PAD, 0), sub_lines, sf, sub_ink, 1.3, align="center", width=W - 2 * PAD)
            self.place(im, layer, 0, y + 36 + (1 - a) * 24, a)
        if mood:
            a = ease((t - 0.4) / 0.5)
            self.place(im, self.m(mood, m_size), (W - m_size) / 2, 1500 - m_size + (1 - a) * 40, a)
        return im

    def cta(self, t):
        im = self.bgs["teal"].copy()
        a = ease(t / 0.5)
        self.place(im, self.m("proud", 440), (W - 440) / 2, 300 + (1 - a) * 40, a)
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


def plan(spec, folder):
    """[(kind, index, seconds, voice_path_or_None)] for every card + the CTA."""
    out = []
    for i, c in enumerate(spec["cards"]):
        v = folder / "voice" / f"card-{i + 1:02d}.mp3"
        secs = c.get("seconds") or max(MIN_CARD, audio_seconds(v) + TAIL)
        out.append(("card", i, secs, v if v.exists() else None))
    v = folder / "voice" / "cta.mp3"
    out.append(("cta", -1, spec.get("cta_seconds") or max(3.0, audio_seconds(v) + TAIL), v if v.exists() else None))
    return out


def render_part(reel, kind, i, seconds, out: Path):
    frames = int(round(seconds * FPS))
    tmp = out.with_name(out.stem + ".part.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                          "-crf", "18", "-pix_fmt", "yuv420p", str(tmp)], stdin=subprocess.PIPE)
    last = None
    for k in range(frames):
        t = k / FPS
        if t > 2.4 and last is not None:  # all animations end by ~2.3 s; hold the last frame
            p.stdin.write(last)
            continue
        frame = reel.card(reel.s["cards"][i], i, t) if kind == "card" else reel.cta(t)
        last = frame.convert("RGB").tobytes()
        p.stdin.write(last)
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit(f"ffmpeg failed on {kind} {i}")
    os.replace(tmp, out)


def main(spec_path, stills=False):
    spec_file = Path(spec_path)
    folder = spec_file.parent
    spec = json.loads(spec_file.read_text(encoding="utf-8"))
    reel = MessageReel(spec, folder)
    parts = plan(spec, folder)
    if stills:
        for kind, i, secs, _ in parts:
            im = reel.card(spec["cards"][i], i, 2.4) if kind == "card" else reel.cta(2.4)
            name = folder / (f"still-{i + 1:02d}.jpg" if kind == "card" else "still-cta.jpg")
            im.convert("RGB").save(name, quality=90)
            print(name, f"{secs:.1f}s")
        return
    videos, audio_inputs = [], []
    for n, (kind, i, secs, voice) in enumerate(parts):
        out = folder / f".part{n:02d}.mp4"
        render_part(reel, kind, i, secs, out)
        videos.append(out)
        audio_inputs.append((voice, secs))
    listing = folder / ".concat.txt"
    listing.write_text("".join(f"file '{v.name}'\n" for v in videos))
    joined = folder / ".joined.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-c", "copy", str(joined)], check=True)
    # audio: each voice line starts 0.25 s into its card, padded to the card's length
    total = sum(s for _, s in audio_inputs)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(joined)]
    filters, labels, start, idx = [], [], 0.0, 1
    for voice, secs in audio_inputs:
        if voice:
            cmd += ["-i", str(voice)]
            ms = int((start + 0.25) * 1000)
            filters.append(f"[{idx}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{idx}]")
            labels.append(f"[a{idx}]")
            idx += 1
        start += secs
    final_tmp = folder / "reel.part.mp4"
    if labels:
        mix = "".join(labels) + f"amix=inputs={len(labels)}:normalize=0,apad,atrim=0:{total:.3f}[aout]"
        cmd += ["-filter_complex", ";".join(filters + [mix]), "-map", "0:v", "-map", "[aout]"]
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100", "-map", "0:v", "-map", f"{idx}:a",
                "-t", f"{total:.3f}"]
    cmd += ["-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(final_tmp)]
    subprocess.run(cmd, check=True)
    os.replace(final_tmp, folder / "reel.mp4")
    reel.card(spec["cards"][0], 0, 2.4).convert("RGB").save(folder / "cover.jpg", quality=90)
    for p_ in videos + [listing, joined]:
        p_.unlink(missing_ok=True)
    print(folder / "reel.mp4", f"{total:.1f}s", "with voice" if labels else "silent")


if __name__ == "__main__":
    main(sys.argv[1], stills="--stills" in sys.argv)
