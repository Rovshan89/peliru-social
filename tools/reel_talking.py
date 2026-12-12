"""PELIRU talks with a recorded voice: the mascot's mouth follows the audio, PELIRU-style cards show the text.
Used to remake Rovshan's old teaching videos without his face (his voice, PELIRU's face).

Usage:
  python3 tools/reel_talking.py posts/<id>/spec.json            # reel.mp4 + cover.jpg
  python3 tools/reel_talking.py posts/<id>/spec.json --stills   # still-NN.jpg, middle of each segment

Spec:
{
  "audio": "source.mp4",          # file in the post folder (video or audio); only its sound is used
  "start": 0, "end": 52.5,        # seconds of the source to keep
  "kicker": "Speaking helpers",
  "segments": [
    {"from": 0, "to": 8, "type": "card", "title": "What do you often do in the evening?", "mood": "thinking"},
    {"from": 20, "to": 46, "type": "list", "title": "Fillers give you time to think",
     "items": [{"en": "Well…", "tr": "AZ Yəni… · TR Şey… · RU Ну…"}]},
    {"from": 46, "to": 52.5, "type": "build", "title": "Example", "text": "Well… I often kinda go to the cinema."}
  ],
  "cta_title": "Don't just know English. Use it.", "cta_button": "Practise speaking with PELIRU",
  "cta_note": "Coming soon on Google Play", "cta_seconds": 3
}
Times are on the kept clip (0 = "start"). A segment's "mood" shows that face while silent.
Content stays between y=250 and y=1500 (Instagram covers the rest).
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brand import *  # noqa: E402,F403
from carousel_message import parse_marked, wrap_marked  # noqa: E402
from reel_mistake import ease, pill  # noqa: E402

W, H, FPS = 1080, 1920, 30
PAD = 80
M_SIZE = 470
M_Y = 1500 - M_SIZE


def loudness(path: Path, start: float, end: float) -> np.ndarray:
    """RMS loudness per video frame (0..1, normalised to the clip's loud parts)."""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(start), "-to", str(end), "-i", str(path),
                          "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    hop = 16000 // FPS
    n = int((end - start) * FPS)
    rms = np.array([np.sqrt(np.mean(pcm[i * hop:(i + 1) * hop] ** 2)) if (i + 1) * hop <= len(pcm) else 0 for i in range(n)])
    ref = np.percentile(rms[rms > 0], 90) if np.any(rms > 0) else 1
    return np.clip(rms / max(ref, 1e-6), 0, 1.5)


class Talking:
    def __init__(self, spec, folder):
        self.s, self.folder = spec, folder
        self.faces = {}
        self.moods = {}
        self.bg = gradient((W, H), PEACH_TOP, PEACH_BOTTOM).convert("RGBA")
        self.cta_bg = gradient((W, H), TEAL, TEAL_DARK).convert("RGBA")
        self.layers = {}

    def face(self, name, size=M_SIZE):
        key = (name, size)
        if key not in self.faces:
            self.faces[key] = Image.open(BRAND / f"peliru-{name}.png").convert("RGBA").resize((size, size), Image.LANCZOS)
        return self.faces[key]

    def mood(self, name, size=M_SIZE):
        key = (name, size)
        if key not in self.moods:
            self.moods[key] = mascot(name, size)
        return self.moods[key]

    def place(self, im, item, x, y, a=1.0):
        if a <= 0:
            return
        if a < 1:
            item = item.copy()
            item.putalpha(item.split()[-1].point(lambda v: int(v * a)))
        im.alpha_composite(item, (int(x), int(y)))

    # ---- text layers (cached per segment) ---------------------------------
    def title_layer(self, text, size=76, color=INK):
        key = ("title", text, size)
        if key not in self.layers:
            d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
            f = font("Black", size, True)
            lines = wrap_marked(d, parse_marked(text), f, W - 2 * PAD)
            h = len(lines) * int(size * 1.12) + 10
            layer = Image.new("RGBA", (W, h), (0, 0, 0, 0))
            ld = ImageDraw.Draw(layer)
            y, space = 0, ld.textlength(" ", font=f)
            for line in lines:
                width = sum(ld.textlength(w, font=f) for w, _ in line) + space * (len(line) - 1)
                x = (W - width) / 2
                for w, hl in line:
                    ld.text((x, y), w, font=f, fill=CORAL_DARK if hl else color)
                    x += ld.textlength(w, font=f) + space
                y += int(size * 1.12)
            self.layers[key] = layer
        return self.layers[key]

    def item_card(self, item):
        key = ("item", item["en"], item.get("tr", ""))
        if key not in self.layers:
            fe, ft = font("ExtraBold", 52, True), font("SemiBold", 27)
            h = 96 if not item.get("tr") else 132
            layer = Image.new("RGBA", (W, h + 24), (0, 0, 0, 0))
            card(layer, (PAD, 4, W - PAD, 4 + h), radius=30, shadow=False, outline=BORDER)
            d = ImageDraw.Draw(layer)
            d.text((PAD + 36, 4 + 18), item["en"], font=fe, fill=TEAL_DARK)
            if item.get("tr"):
                size = 27
                while size > 18 and d.textlength(item["tr"], font=font("SemiBold", size)) > W - 2 * PAD - 70:
                    size -= 1
                d.text((PAD + 38, 4 + 88), item["tr"], font=font("SemiBold", size), fill=MUTED)
            self.layers[key] = layer
        return self.layers[key]

    # ---- frame ----------------------------------------------------------
    def frame(self, t, level, seg, seg_t, blink):
        im = self.bg.copy()
        d = ImageDraw.Draw(im)
        pill(d, (0, 262), self.s.get("kicker", "PELIRU").upper(), font("Bold", 34), WHITE, TEAL, center_w=W)
        kind = seg.get("type", "card") if seg else "none"
        if kind == "card":
            a = ease(seg_t / 0.45)
            lay = self.title_layer(seg["title"], 84)
            self.place(im, lay, 0, 400 + (1 - a) * 30, a)
            if seg.get("sub"):
                sub = self.title_layer(seg["sub"], 46, MUTED)
                self.place(im, sub, 0, 400 + lay.height + 30, ease((seg_t - 0.4) / 0.45))
        elif kind == "list":
            lay = self.title_layer(seg["title"], 58)
            self.place(im, lay, 0, 370, ease(seg_t / 0.4))
            y = 370 + lay.height + 22
            n = len(seg["items"])
            span = max(1.0, min(6.0, (seg["to"] - seg["from"]) * 0.4))
            for i, it in enumerate(seg["items"]):
                c = self.item_card(it)
                a = ease((seg_t - 0.4 - i * span / n) / 0.45)
                self.place(im, c, (1 - a) * 60, y, a)
                y += c.height - 6
        elif kind == "build":
            lay = self.title_layer(seg["title"], 58)
            self.place(im, lay, 0, 380, ease(seg_t / 0.4))
            words = seg["text"].split()
            dur = max(0.5, (seg["to"] - seg["from"]) - 1.0)
            shown = words[: max(1, int(len(words) * min(1, seg_t / dur)) + 1)]
            f = font("Bold", 50)
            lines = wrap(d, " ".join(shown), f, W - 2 * PAD - 72)
            box_h = 48 + len(lines) * 66
            card(im, (PAD, 380 + lay.height + 24, W - PAD, 380 + lay.height + 24 + box_h), radius=34)
            text_block(ImageDraw.Draw(im), (PAD + 36, 380 + lay.height + 48), lines, f, INK, 1.32)
        # mascot: talk while there is sound, else the segment's mood; smaller under a list
        size = 300 if kind == "list" else M_SIZE
        my = 1500 - size
        bob = np.sin(t * 2.2) * 6
        talking = level > 0.12 or not (seg and seg.get("mood"))
        if talking:
            name = "speaking-mouth-closed" if level < 0.18 else ("speaking-mouth-round" if level < 0.55 else "speaking")
            face = self.face(name, size)
        else:
            face = self.mood(seg["mood"], size)
        self.place(im, face, (W - size) / 2, my + bob)
        if blink and talking:
            self.place(im, self.face("blink-eyes", size), (W - size) / 2, my + bob)
        return im

    def cta(self, t):
        im = self.cta_bg.copy()
        a = ease(t / 0.5)
        self.place(im, self.mood("proud"), (W - M_SIZE) / 2, 280 + (1 - a) * 40, a)
        d = ImageDraw.Draw(im)
        tf = fit_font(d, self.s["cta_title"], "Black", W - 2 * PAD, 100, 70, max_lines=2)
        y = text_block(d, (PAD, 820), wrap(d, self.s["cta_title"], tf, W - 2 * PAD), tf, WHITE, 1.1,
                       align="center", width=W - 2 * PAD)
        box = pill(d, (0, y + 50), self.s["cta_button"], font("Bold", 42), WHITE, CORAL, 44, 28, center_w=W)
        nf = font("SemiBold", 36)
        for i, ln in enumerate([self.s.get("cta_note", ""), HANDLE]):
            d.text(((W - d.textlength(ln, font=nf)) / 2, box[3] + 40 + i * 56), ln, font=nf, fill=(220, 243, 239))
        return im


def segment_at(spec, t):
    for seg in spec["segments"]:
        if seg["from"] <= t < seg["to"]:
            return seg, t - seg["from"]
    return None, 0.0


def main(spec_path, stills=False):
    spec_file = Path(spec_path)
    folder = spec_file.parent
    spec = json.loads(spec_file.read_text(encoding="utf-8"))
    src = folder / spec["audio"]
    start, end = float(spec.get("start", 0)), float(spec["end"])
    clip = end - start
    tk = Talking(spec, folder)
    if stills:
        lv = loudness(src, start, end)
        for i, seg in enumerate(spec["segments"]):
            t = min(seg["to"] - 0.1, seg["from"] + 4.0)
            tk.frame(t, float(lv[min(len(lv) - 1, int(t * FPS))]), seg, t - seg["from"], False) \
              .convert("RGB").save(folder / f"still-{i + 1:02d}.jpg", quality=88)
        tk.cta(2.0).convert("RGB").save(folder / "still-cta.jpg", quality=88)
        print("stills written")
        return
    lv = loudness(src, start, end)
    lv = np.convolve(lv, np.ones(2) / 2, mode="same")  # a little smoothing: less flicker
    cta_s = float(spec.get("cta_seconds", 3))
    total = clip + cta_s
    vid = folder / ".talk.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                          "-pix_fmt", "yuv420p", str(vid)], stdin=subprocess.PIPE)
    for k in range(int(round(total * FPS))):
        t = k / FPS
        if t < clip:
            seg, st = segment_at(spec, t)
            blink = (k % 105) < 4  # a blink every 3.5 s
            im = tk.frame(t, float(lv[min(len(lv) - 1, k)]), seg, st, blink)
        else:
            im = tk.cta(t - clip)
        p.stdin.write(im.convert("RGB").tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("ffmpeg failed")
    out_tmp = folder / "reel.part.mp4"
    # the original voice for the clip, then silence under the PELIRU ending; gentle fade-out
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(vid), "-ss", str(start), "-to", str(end), "-i", str(src),
                    "-filter_complex", f"[1:a]aresample=44100,afade=t=out:st={clip - 0.6:.2f}:d=0.6,apad[a]",
                    "-map", "0:v", "-map", "[a]", "-t", f"{total:.3f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
                    "-movflags", "+faststart", str(out_tmp)], check=True)
    os.replace(out_tmp, folder / "reel.mp4")
    vid.unlink(missing_ok=True)
    seg0 = spec["segments"][0]
    tk.frame(seg0["from"] + 3, 0.6, seg0, 3, False).convert("RGB").save(folder / "cover.jpg", quality=90)
    print(folder / "reel.mp4", f"{total:.1f}s")


if __name__ == "__main__":
    main(sys.argv[1], stills="--stills" in sys.argv)
