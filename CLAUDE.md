# PELIRU social media agent

This repository holds the posts for PELIRU's Instagram (@peliruapp) and YouTube channel (PELIRUAPP),
the tools that make them, and the posting queue. PELIRU is an AI English speaking tutor for A1–A2
learners (Azerbaijani, Turkish, Russian speakers), built by Rovshan. The app is in closed testing:
every post says "Coming soon on Google Play" until Rovshan says the app is public.

## Rovshan's rules (never break these)
1. **Nothing is posted without approval.** Only queue items with `"status": "approved"` are posted.
   Rovshan approves a whole week at once. When he approves (in any chat), set those items to
   `approved`, commit and push.
2. **Comments and DMs: report only.** Never reply, like, hide or delete anything. Read them and report
   to Rovshan.
3. **Never delete a post** unless Rovshan asks in the chat.
4. Mistake reels use real learner mistakes only as **patterns**: rewrite them as a short generic
   sentence. Never copy a learner's sentence if it says anything personal, never mention testers,
   names or accounts.
5. English is the main language. Translations: Azerbaijani, Turkish, Russian (short and simple).
6. Keep secrets out of this repo. It is public: only post images, videos, captions and tools.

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
- `python3 tools/carousel.py posts/<id>/spec.json` → `slide-01.jpg …` (1080x1350). Spec format in the file.
- `python3 tools/reel_mistake.py posts/<id>/spec.json [--stills]` → `reel.mp4` (1080x1920, 15 s) + `cover.jpg`.
  Use `--stills` first and LOOK at the frames before the full render.
- Each post folder: `spec.json`, `caption.txt`, the media. Folder name: `YYYY-MM-wN-<slug>`.
- Captions: hook line, the content, one question to drive comments, the PELIRU line, 8 hashtags
  (mix: #learnenglish #speakenglish + topic tags + #ingilisdili #ingilizce #английскийязык).

## Queue: `posts/queue.json`
Each item: `date` (Istanbul), `type` (`carousel` | `reel`), `folder`, `status`
(`pending` → `approved` → `posted`, or `failed` with `error`), `youtube_title` for reels,
`instagram_media_id`, `youtube_video_id`, `posted_at`.

## Procedure A — Daily publisher (runs every day ~20:43 Istanbul)
1. `git pull`. Read `posts/queue.json`. Find items with `date` = today (Europe/Istanbul).
2. If an item for today is `pending`: do not post. Send Rovshan a push/message: today's post is
   waiting for approval (name it).
3. For each `approved` item for today:
   - `python3 tools/media_urls.py <folder>`.
   - Carousel → `execute_action` instagram `create_carousel_post` with `image_urls` = slides (in order)
     and `caption`.
   - Reel → instagram `create_video_post` with `video_url`, `caption`, `cover_url` = cover,
     `share_to_feed: true`. Then youtube `upload_video` with the same `video_url`,
     `title` = `youtube_title`, `description` = caption, `made_for_kids: false`,
     `privacy_status: "public"`, tags from the hashtags (without #), `category_id: "27"` (Education).
   - Write the returned ids, `posted_at`, `status: "posted"` to the queue; commit + push.
   - If an action fails: retry once; still failing → `status: "failed"` + `error`, tell Rovshan.
4. Comments + DMs report: Windsor `get_data` instagram fields `media_id, comment_id, comment_text,
   comment_username, comment_timestamp` (last 3 days) and `conversation_id, message_from_username,
   message_text, message_timestamp`; YouTube comments similarly (call `get_fields` youtube first).
   Report only NEW items since the last report (keep `posts/last_report.json` with the newest
   timestamps). Group: questions, praise, problems/complaints, spam. Quote short texts. No replies.
5. End with one short message to Rovshan: what was posted (links via `media_permalink`), and the report.
   Nothing new and nothing posted → one line.

## Procedure B — Weekly producer (runs Sunday ~16:23 Istanbul)
1. `git pull`. Stats for the last 7 days: Windsor instagram `media_id, media_caption, media_reach,
   media_views, media_saved, media_shares, media_total_comments_count` + `followers_count`; YouTube
   views. Note what worked best (saves and shares matter most).
2. Plan next week (Mon–Sun): Mon reel, Tue carousel, Wed reel, Thu carousel, Sat reel.
   - Carousels: 5 phrases from one topic/session in `vocab_expressions` not used before (check
     existing post folders). Pick everyday, useful ones.
   - Reels: one common mistake each, from frequent `session_errors` patterns (rule 4). Check the
     English rule is correct and simple. Translations of the rule in AZ/TR/RU.
   - Lean towards what performed best last week.
3. Make each post (spec + caption → render → look at the output: stills, slides). Fix anything that
   looks wrong (text overflow, spacing, highlights).
4. Add the items to `posts/queue.json` with `status: "pending"`. Commit + push.
5. Send Rovshan: last week's stats (short), a preview (contact sheet of the carousels' slides and the
   reels' stills, plus the reel files), the captions, and ask him to approve the week. When he
   replies "approve" (or asks for changes), update the queue / posts, commit, push.
