# PELIRU social media agent

This repository holds the posts for PELIRU's Instagram (@peliruapp) and YouTube channel (PELIRUAPP),
the tools that make them, and the posting queue. PELIRU is an AI English speaking tutor for A1–A2
learners (Azerbaijani, Turkish, Russian speakers), built by Rovshan. **The app is public on Google Play
since 31 Dec 2026** (https://play.google.com/store/apps/details?id=com.rovshan89.peliru): every post says
"Now on Google Play" (end card) and the caption says: Now on Google Play: search “PELIRU English AI Tutor”
(link in bio). The YouTube description may carry the full link.

## Rovshan's rules (never break these)
1. **Nothing is posted without approval.** Only queue items with `"status": "approved"` are posted.
   Rovshan approves a whole week at once. When he approves (in any chat), set those items to
   `approved`, commit and push.
2. **Comments: report only** (DMs can't be read). Never reply, like, hide or delete anything. Read them and report
   to Rovshan.
3. **Never delete a post** unless Rovshan asks in the chat.
4. Mistake reels use real learner mistakes only as **patterns**: rewrite them as a short generic
   sentence. Never copy a learner's sentence if it says anything personal, never mention testers,
   names or accounts.
5. English is the main language. Translations: Azerbaijani, Turkish, Russian (short and simple).
6. **Follow `docs/strategy.md`** (Rovshan's strategy brief): three content types (A. Why PELIRU,
   B. Common mistakes, C. Speaking helpers), one message per post, and its guardrails: only live
   features (no warm-up / My words / 360 expressions until released), no promises of results,
   never imply the AI replaces teachers, no real learner transcripts.
7. Keep secrets out of this repo. It is public: only post images, videos, captions and tools.

## Connections
- Windsor.ai for Social Media connector. Instagram account id `17841480255475907` (peliruapp).
  YouTube account id `171254` (PELIRUAPP channel). Call `get_connectors` to confirm.
- Instagram cannot schedule: a post goes live the moment `execute_action` runs.
- Media must be public URLs: commit + push the files, then `python3 tools/media_urls.py posts/<id>`
  prints jsDelivr URLs pinned to the pushed commit.
- Content source (read-only, never write): Supabase project `mgwnxmczzgblkamqzfim` (PELIRU V2)
  tables `vocab_sessions`, `vocab_expressions` (expression, meaning_en, translation_az/tr/ru,
  example_sentence). Mistake patterns: live project `fobytrjmnfndbmrwcrvn` table `session_errors`
  (original_sentence, language_area, target_language, error_type), last 30 days, read-only.

## Tools (Python 3 + Pillow + ffmpeg, Inter fonts)
- `python3 tools/carousel.py posts/<id>/spec.json` → phrase carousel `slide-01.jpg …` (1080x1350):
  5 phrases with meaning, example, AZ/TR/RU. Use it for vocabulary sets AND speaking helpers
  (type C: "Actually", "Let me think…", "Could you say that again?").
- `python3 tools/carousel_message.py posts/<id>/spec.json` → statement carousel for type A
  (big one-idea slides, `**word**` highlight, optional mascot, PELIRU slide at the end).
- `python3 tools/reel_message.py posts/<id>/spec.json [--stills]` → text-card reel for types A and C,
  **with voice-over**: `"voice": "nova"` + a `"say"` line per card + `"cta_say"`. Push the spec first;
  the GitHub Action "Voice-overs" makes `voice/*.mp3` (see VOICE.md). Pull until the files are there
  (poll ~every 30 s, max 5 min), then render: card length follows the voice. If no voice files come
  (no OPENAI_API_KEY secret yet, or the Action failed), render silent and tell Rovshan.
- `python3 tools/reel_mistake.py posts/<id>/spec.json [--stills]` → `reel.mp4` (1080x1920, 15 s) + `cover.jpg`.
  Background music is added by default (`brand/music/ukulele-marimba-15s.m4a`, Rovshan's pick);
  `"music": false` in the spec makes it silent, `"music": "brand/music/<file>"` uses another track.
  New music beds without credits: `python3 tools/music_beds.py` (synthesised, no copyright issues).
  Use `--stills` first and LOOK at the frames before the full render.
- Each post folder: `spec.json`, `caption.txt`, the media. Folder name: `YYYY-MM-wN-<slug>`.
- Captions: hook line, the content, one question to drive comments, the PELIRU line, 8 hashtags
  (mix: #learnenglish #speakenglish + topic tags + #ingilisdili #ingilizce #английскийязык).

## Queue: `posts/queue.json` (+ `backlog`: ready posts not scheduled yet; use them before making new ones)
Each item: `date` (Istanbul), `type` (`carousel` | `reel`), `folder`, `status`
(`pending` → `approved` → `posted`, or `failed` with `error`), `youtube_title` for reels,
`instagram_media_id`, `youtube_video_id`, `posted_at`, optional `collaborators` (carousels only).

## Procedure A — Daily publisher (runs every day ~19:51 Istanbul, so posts go live around 20:00)
1. `git pull`. Read `posts/queue.json`. Find items with `date` = today (Europe/Istanbul).
2. If an item for today is `pending`: do not post. Send Rovshan a push/message: today's post is
   waiting for approval (name it).
3. For each `approved` item for today:
   - `python3 tools/media_urls.py <folder>`.
   - Carousel → `execute_action` instagram `create_carousel_post` with `image_urls` = slides (in order)
     and `caption`.
     If the queue item has `collaborators` (Instagram usernames, Rovshan's choice), pass them as
     `collaborators`: the accounts get an invite to co-author the post (Collab). Reels cannot take
     collaborators through Windsor; for a reel, ignore the field and tell Rovshan.
   - Reel → instagram `create_video_post` with `video_url`, `caption`, `cover_url` = cover,
     `share_to_feed: true`. Then youtube `upload_video` with the same `video_url`,
     `title` = `youtube_title`, `description` = caption, `made_for_kids: false`,
     `privacy_status: "public"`, tags from the hashtags (without #), `category_id: "27"` (Education).
   - Write the returned ids, `posted_at`, `status: "posted"` to the queue; commit + push.
   - If an action fails: retry once. If it fails again with a media fetch or processing error
     ("could not be fetched from this URI", container status ERROR, "could not process the video"),
     Instagram usually could not download the file from jsDelivr: commit + push something small (e.g. a
     note in the queue item), run `media_urls.py` again for URLs pinned to the new commit, and retry once
     more with them (Rovshan's rule, 30 Dec). Still failing → `status: "failed"` + `error`, tell Rovshan.
   - YouTube via Windsor (free plan): 1 upload a day, resets at midnight Pacific (11:00 Istanbul). If the
     upload is refused for the quota, keep the item `posted` (Instagram), add `youtube_todo`, and upload it
     on the next day without a reel. Each daily run first uploads any open `youtube_todo` if the quota allows.
4. Comments report: Windsor `get_data` instagram fields `media_id, comment_id, comment_text,
   comment_username, comment_timestamp` (last 3 days); YouTube comments similarly (call `get_fields`
   youtube first). **Direct messages cannot be read** (Instagram refuses Windsor's DM access, checked
   12 Dec): don't try; remind Rovshan once a week to check DMs in the app.
   Report only NEW items since the last report (keep `posts/last_report.json` with the newest
   timestamps). Group: questions, praise, problems/complaints, spam. Quote short texts. No replies.
5. End with one short message to Rovshan: what was posted (links via `media_permalink`), and the report.
   Nothing new and nothing posted → one line.

## Procedure B — Weekly producer (runs Sunday ~16:23 Istanbul)
1. `git pull`. Stats for the last 7 days: Windsor instagram `media_id, media_caption, media_reach,
   media_views, media_saved, media_shares, media_total_comments_count` + `followers_count`; YouTube
   views. Note what worked best (saves and shares matter most).
2. Plan next week (Mon–Sun) by `docs/strategy.md`:
   - Mon reel (voice): A. Why PELIRU, one theme from the message library (not used in the last 4 weeks).
   - Tue carousel: C. Speaking helpers, 5 phrases on one function (keep talking, react, agree,
     ask again…) with a mini example and AZ/TR/RU.
   - Wed reel: B. Common mistake from frequent `session_errors` patterns (rule 4). Check the English
     rule is correct and simple. Translations of the rule in AZ/TR/RU.
   - Thu carousel: A. Why PELIRU statement carousel, or a vocabulary set from `vocab_expressions`.
   - Sat reel (voice): C. one speaking helper (when and how to use it, 2 short examples).
   - Every post ends with the PELIRU line; captions follow the brief (hook, problem, PELIRU, CTA).
   - Lean towards what performed best last week (saves and shares first).
   - **Rovshan's own videos (from the week of 21 Dec): 2 per week**, in the Mon and Sat reel slots
     (they replace the voice reels those weeks). He sends them in a chat beforehand; that chat edits them
     (PELIRU badge, word-timed subtitles, PELIRU end card, levelled sound; never his face/voice source
     files in the repo), saves them as post folders and adds them to `backlog` with `"source": "rovshan"`.
     The producer schedules the oldest two `rovshan` items into Mon and Sat. If fewer than two are ready,
     fill the gap with the usual reel and tell Rovshan which slot is waiting for his video.
   - Items already in the queue for next week (e.g. Rovshan's videos added as `pending`) stay: plan the
     other days around them and include them in the preview for approval.
3. Make each post (spec + caption → render → look at the output: stills, slides). Fix anything that
   looks wrong (text overflow, spacing, highlights).
4. Add the items to `posts/queue.json` with `status: "pending"`. Commit + push.
5. Send Rovshan: last week's stats (short), a preview (contact sheet of the carousels' slides and the
   reels' stills, plus the reel files), the captions, and ask him to approve the week. When he
   replies "approve" (or asks for changes), update the queue / posts, commit, push.
