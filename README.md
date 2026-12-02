# Candlewyrm pipeline

Production code for the Candlewyrm channel: dark orchestral music, painted worlds, original poetry.

- `music/music_engine.py` — orchestral sampler built on VSCO 2 Community Edition (CC0). Fetch samples with `scripts/get_samples.sh`.
- `scores/` — one script per chapter cue; each renders a WAV.
- `fonts/` — Cinzel (SIL Open Font License).

Rendered media is never committed; it is published from each run's output folder.
