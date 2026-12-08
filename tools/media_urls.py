"""Print the public jsDelivr URLs of a post's media, pinned to the current commit.

Usage: python3 tools/media_urls.py posts/<id>
Run it only after the post's files are committed AND pushed (Instagram fetches them from GitHub).
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
folder = Path(sys.argv[1])
sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
base = f"https://cdn.jsdelivr.net/gh/Rovshan89/peliru-social@{sha}/{folder.as_posix()}"
files = sorted(p.name for p in (ROOT / folder).iterdir() if p.suffix in (".jpg", ".mp4"))
out = {
    "slides": [f"{base}/{f}" for f in files if f.startswith("slide-")],
    "video": next((f"{base}/{f}" for f in files if f == "reel.mp4"), None),
    "cover": next((f"{base}/{f}" for f in files if f == "cover.jpg"), None),
    "caption": (ROOT / folder / "caption.txt").read_text(encoding="utf-8").strip(),
}
print(json.dumps(out, ensure_ascii=False, indent=2))
