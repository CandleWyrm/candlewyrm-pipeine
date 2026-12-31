# Candlewyrm: channel rulebook for every Claude session

Candlewyrm is Evan's YouTube + Instagram channel: hour-long dark orchestral music videos with painted
scenes and original poetry, for reading, studying, sleeping and quieting the mind. Videos come in
**chronicles** (story arcs). Scheduled Claude sessions run the channel; Evan only uploads the weekly
long video in YouTube Studio (Windsor's YouTube upload is capped at 100 MB).

Story bible for the current chronicle: https://claude.ai/artifact/FGpL8a4tzwCdjj5hhwDTtj (Claude Docs
doc "Chronicle I — The Journeyman"; read it with the Claude Docs tools). Channel plan:
https://claude.ai/artifact/VbLFMnGuAYpXWaTQfAMQrk. State lives in `state/channel_state.json`.

## Brand rules (never break)
- Tone: dark, melancholy, dramatic, always one warm light. Fonts: Cinzel (fonts/). Gold text (248,232,196).
- The Journeyman is never shown by face: silhouettes, hands, from behind.
- Poems are original (or pre-1929 public domain, credited). Never copyrighted modern text.
- Music: only our own scores from `music/music_engine.py` (VSCO 2 CE samples, CC0). Evan's taste:
  warm, no harsh edge; drama comes from *adding a dramatic instrument* (booming bass, drum, lone horn),
  not from everything getting louder. Storm sections ~6 dB above calm, no more.
- Paintings: ImagineArt connector (free plan: model imagine-art-2.0, 100 credits/day, 25 per image =
  4 images/day). Download from asset.imagine.art (allowed host).
- Instagram posts: always `is_ai_generated: true`. YouTube: category 10 (Music), not made for kids.
- Poetry voice test (Dec 10 – Jan 10): Shorts alternate Voice A (modern dramatic free verse) and
  Voice B (archaic: thee/thine, rhyme, meter). Chapters use Voice A until the test is decided.

## Layout
- `music/music_engine.py` sampler · `video/scene_render.py` scene animator · `video/shorts.py` 9:16 shorts
- `chapters/chN/` per-chapter scripts: `chN_score.py`, `chN_video.py`, `shorts_spec.py`, `youtube_details.txt`
- `assets/chN/` paintings + thumbnail · `queue/shorts.json` posting queue · `state/` channel state
- Rendered media never goes on `main`. Public files for Windsor go on the orphan **`media`** branch
  (clone it separately with `--depth 1 --branch media`); raw URL:
  `https://raw.githubusercontent.com/CandleWyrm/candlewyrm-pipeine/media/<path>`. Max 100 MB per file.

## Setup in a fresh session
1. Attach the repo (add_repo CandleWyrm/candlewyrm-pipeine, push access) and clone it to /home/claude/candlewyrm-pipeine.
2. Heavy runs only: `VSCO=/home/claude/vsco scripts/get_samples.sh` (samples, ~650 MB);
   `pip install --break-system-packages soundfile opencv-python-headless` if missing.
3. Commit with user Claude <noreply@anthropic.com>; push with `git -c push.negotiate=true push`.

## Job: daily Short (lean; no rendering)
1. Read `queue/shorts.json`; take the first item with `posted_at == null`. If none, notify Evan
   ("Shorts queue empty") and stop.
2. Windsor `youtube` `upload_video` (account 144131): video_url=file, title, description,
   made_for_kids=false, privacy_status=public, category_id="10", tags from the chapter's details.
3. Windsor `instagram` `create_video_post` (account 17841470869250029): video_url=file,
   caption=instagram_caption, share_to_feed=true, is_ai_generated=true.
4. Write the returned ids + ISO time into the item, commit "Queue: posted <id>", push.
5. If any chapter is "ready to upload", do "Job: upload desk" steps 1-3.
6. Push-notify a one-line summary with both links. If a post fails, keep the other, record the
   error in `state/channel_state.json` notes, and say so in the notification.

## Job: weekly chapter build (heavy)
Goal: the next chapter (per the story bible) ready for Evan to upload, plus its 8 Shorts queued.
1. Paintings: one per visual beat in the bible (16:9). Max 4 per day on the free plan; the Friday run
   paints the first 4, Saturday paints the rest. Save to `assets/chN/`, commit. Look at each image;
   regenerate (if credits allow) any with text, faces, or wrong mood.
2. Score: copy `chapters/ch1/ch1_score.py` to `chN_score.py` and rewrite the five 12-minute sections
   to follow the bible's music arc (Chapter II has no storm: its peak is awe — swell, not drums).
   Render `chN_score.wav` (~3 min CPU). Check per-minute RMS: calm ≈ -22 dBFS, peaks ≤ 7 dB above.
3. Video: copy `ch1_video.py`, set scenes (light/beam/rain positions measured on each painting),
   poems at the bible's beats, 5 scenes x 12 min. `render` (~25 min) then `assemble`. Must be
   86400 frames and < 400 MB. Check stills at 6+ timestamps before delivering.
4. Thumbnail (style of `assets/ch1/thumbnail.jpg`: CHAPTER N / title / THE JOURNEYMAN), and
   `youtube_details.txt` (title "The Journeyman, Chapter N: <Title> | Dark Orchestral Music for ...").
5. Shorts: `shorts_spec.py` for the chapter (8 items, A/B alternating), render, push to `media`,
   append to `queue/shorts.json` (YouTube link filled in after Evan uploads; until then
   "Full chapter on Candlewyrm").
6. Deliver with SendUserFile: video, thumbnail, details file. Record this run's link
   (https://claude.ai/code/session_..., the Claude-Session line in your commits) as the chapter's
   `run_url` in the state file. Push-notify Evan: "Chapter N ready to upload", with the upload desk
   link and the run link. Final chapter of a chronicle: also build the Nocturne (2.5–3 h, calm
   passages only, see bible) and deliver it the same week.
   Evan can't open .txt file cards: also paste each video's full `youtube_details.txt` into the run's
   message to him (SendUserMessage), in copy-ready blocks: title, description, tags, then settings.
7. Update `state/channel_state.json`, refresh the upload desk (below), commit, push.

## Job: upload desk (part of the jobs above and below)
Evan's one page for finding finished videos: https://claude.ai/artifact/WJJEMtMjsfiaDqa9qqhdTB
(slug in state `upload_desk`). Keep it true; he bookmarks it.
1. Read the channel's videos with Windsor. If a public one matches a "ready to upload" chapter's title
   in `youtube_details.txt`, set that chapter to "live" with its `youtube_id` and `published` date, and
   put the link in its unposted Shorts' descriptions in `queue/shorts.json`.
2. If the state changed, run `python3 scripts/build_upload_desk.py` (needs Pillow). It stops if a ready
   chapter has no `run_url`. Commit and push the state.
3. Republish `desk/index.html` to that same slug (get_artifact for the base version, then
   publish_files). Never make a second page. If it fails, say so in the notification.

## Job: weekly review (Sunday)
First do "Job: upload desk". Any reminder to upload includes the upload desk link.
Windsor read tools: YouTube + Instagram views, watch time, retention, subscribers, per Short with
its voice (A/B). Append a dated summary to `state/channel_state.json` notes; after Jan 10 decide the
poetry voice. Notify Evan with 3 lines: growth, best Short, any change made.

## Never
- Never publish a long video or delete anything public without Evan saying so.
- Never exceed the 4-images/day credit budget silently; if short, notify and continue next day.
- Never leave a run without a notification: success, partial, or failure.
