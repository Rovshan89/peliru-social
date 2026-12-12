"""Make voice-over MP3s for reels with OpenAI text-to-speech. Runs in the GitHub Action
(.github/workflows/voice.yml), which holds the OPENAI_API_KEY secret. Never run with a key in chat.

For every posts/*/spec.json that has "voice" (a voice name) and cards with "say":
  voice/card-NN.mp3 for each card, voice/cta.mp3 for "cta_say".
A line is (re)made only when its text, voice or style changed (tracked in voice/manifest.json),
so re-running costs nothing.
"""
import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL = "gpt-4o-mini-tts"
STYLE = ("Warm, friendly English teacher. Speak clearly and a little slower than normal, "
         "with natural pauses, for beginner learners (A1-A2). Encouraging, never dramatic.")


def tts(text: str, voice: str, style: str) -> bytes:
    body = json.dumps({"model": MODEL, "voice": voice, "input": text, "instructions": style,
                       "response_format": "mp3"}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/audio/speech", data=body, method="POST",
                                 headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def lines_of(spec):
    for i, c in enumerate(spec.get("cards", [])):
        if c.get("say"):
            yield f"card-{i + 1:02d}", c["say"]
    if spec.get("cta_say"):
        yield "cta", spec["cta_say"]


def main():
    made = 0
    for spec_file in sorted(ROOT.glob("posts/*/spec.json")):
        spec = json.loads(spec_file.read_text(encoding="utf-8"))
        voice = spec.get("voice")
        if not voice:
            continue
        style = spec.get("voice_style", STYLE)
        out = spec_file.parent / "voice"
        manifest_file = out / "manifest.json"
        manifest = json.loads(manifest_file.read_text()) if manifest_file.exists() else {}
        wanted = {}
        for name, text in lines_of(spec):
            key = hashlib.sha1(f"{MODEL}|{voice}|{style}|{text}".encode()).hexdigest()
            wanted[name] = key
            mp3 = out / f"{name}.mp3"
            if manifest.get(name) == key and mp3.exists():
                continue
            out.mkdir(exist_ok=True)
            mp3.write_bytes(tts(text, voice, style))
            manifest[name] = key
            made += 1
            print("made", mp3.relative_to(ROOT))
        for name in list(manifest):  # drop lines that were removed from the spec
            if name not in wanted:
                (out / f"{name}.mp3").unlink(missing_ok=True)
                manifest.pop(name)
        if wanted:
            manifest_file.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{made} voice line(s) made")


if __name__ == "__main__":
    if not os.environ.get("OPENAI_API_KEY"):
        # Not an error: the secret is simply not added yet; reels are rendered silent meanwhile.
        print("OPENAI_API_KEY secret is not set yet; no voice lines made")
        sys.exit(0)
    main()
