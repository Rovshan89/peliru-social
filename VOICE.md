# Voice-overs for reels

**ElevenLabs (preferred, Rovshan's choice):** add the repository secret `ELEVENLABS_API_KEY`
(ElevenLabs → Profile → API keys; give it Text to Speech access only). In a spec set
`"voice_provider": "elevenlabs"` and `"voice": "<voice id>"` (ElevenLabs → Voices → ⋯ → Copy voice ID).
For a talking-PELIRU reel (`tools/reel_talking.py`) write the whole script as `"narration"` and set
`"audio": "voice/narration.mp3"`: PELIRU's mouth follows the ElevenLabs voice.


Reels made with `tools/reel_message.py` can speak. Each card's `"say"` line (and `"cta_say"`) becomes an
MP3 made by OpenAI text-to-speech in a GitHub Action, so no key is ever needed on a laptop or in a chat.

## One-time setup (Rovshan)
1. Make an OpenAI API key just for this (platform.openai.com → API keys), ideally in its own project
   with a small monthly limit (e.g. $5). A reel uses about 400–600 characters: well under 1 cent.
2. GitHub → Rovshan89/peliru-social → Settings → Secrets and variables → Actions →
   New repository secret: name `OPENAI_API_KEY`, value = the key. Never paste it anywhere else.

## How it works
1. The agent adds `"voice": "nova"` and `"say"` lines to a post's `spec.json`, commits and pushes.
2. The "Voice-overs" Action runs (about 1 minute), creates `posts/<id>/voice/card-NN.mp3` + `cta.mp3`
   and commits them. Only changed lines are re-made.
3. The agent pulls, renders the reel (card length follows the voice), LISTENS for problems by
   checking durations, and pushes `reel.mp4`.

Voices: `nova` (bright, friendly; default), `coral`, `sage` (calm), `ash`, `echo` (male), `onyx` (deep male).
Style can be changed per post with `"voice_style"`.

## Your own voice instead
Record each line as a voice note, name the files `card-01.mp3 … cta.mp3`, put them in
`posts/<id>/voice/` (or send them to Claude), and leave `"voice"` out of the spec so the Action
doesn't overwrite them. The reel uses whatever files are there.
