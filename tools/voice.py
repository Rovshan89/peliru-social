"""Make voice-over MP3s for reels with ElevenLabs or OpenAI text-to-speech. Runs in the GitHub Action
(.github/workflows/voice.yml), which holds the API keys as secrets. Never run with a key in chat.

For every posts/*/spec.json that has "voice":
  voice/card-NN.mp3 for each card with "say", voice/cta.mp3 for "cta_say",
  voice/narration.mp3 for "narration" (one long take, e.g. for tools/reel_talking.py).
"voice_provider": "elevenlabs" → "voice" is an ElevenLabs voice id (default model eleven_multilingual_v2);
otherwise OpenAI ("voice": nova, coral, sage…).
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


def tts_elevenlabs(text: str, voice_id: str, model: str) -> bytes:
    body = json.dumps({"text": text, "model_id": model,
                       "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}}).encode()
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
                                 data=body, method="POST",
                                 headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"],
                                          "Content-Type": "application/json", "Accept": "audio/mpeg"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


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
    if spec.get("narration"):
        yield "narration", spec["narration"]


def main():
    made = 0
    for spec_file in sorted(ROOT.glob("posts/*/spec.json")):
        spec = json.loads(spec_file.read_text(encoding="utf-8"))
        voice = spec.get("voice")
        if not voice:
            continue
        provider = spec.get("voice_provider", "openai")
        if provider == "elevenlabs" and not os.environ.get("ELEVENLABS_API_KEY"):
            print(f"skip {spec_file.parent.name}: ELEVENLABS_API_KEY secret is not set")
            continue
        if provider != "elevenlabs" and not os.environ.get("OPENAI_API_KEY"):
            print(f"skip {spec_file.parent.name}: OPENAI_API_KEY secret is not set")
            continue
        style = spec.get("voice_style", STYLE) if provider != "elevenlabs" else spec.get("voice_model", "eleven_multilingual_v2")
        out = spec_file.parent / "voice"
        manifest_file = out / "manifest.json"
        manifest = json.loads(manifest_file.read_text()) if manifest_file.exists() else {}
        wanted = {}
        for name, text in lines_of(spec):
            key = hashlib.sha1(f"{provider}|{MODEL}|{voice}|{style}|{text}".encode()).hexdigest()
            wanted[name] = key
            mp3 = out / f"{name}.mp3"
            if manifest.get(name) == key and mp3.exists():
                continue
            out.mkdir(exist_ok=True)
            mp3.write_bytes(tts_elevenlabs(text, voice, style) if provider == "elevenlabs" else tts(text, voice, style))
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
    # A missing secret is not an error: those posts are skipped and rendered silent meanwhile.
    main()
