---
name: blender-3d-documentary
description: >-
  End-to-end production workflow for making 10-15 minute 3D archive-style documentaries
  using Blender 5+ (Python bpy / Blender MCP), real public-domain archives, Natural Earth +
  AWS Terrain Tiles, ElevenLabs + faster-whisper word timings, and Python/ffmpeg audio mixing.
  Use when the user wants to produce a long-form 3D documentary, historical explainer, true-crime
  or archive-visual film in Blender, or asks to run any stage of the 3D documentary pipeline
  (fact-checking, chapter outline, reference study, style frames, asset library, mannequin rigging,
  long-take hidden cuts, render budgeting, post-grading, or peak-aligned sound mixing).
---

# Blender 3D Documentary Production Workflow

Turn a story idea into a finished **10–15 minute 3D archive-style documentary** in Blender, built chapter by chapter with consistent look, real historical archives, long takes with hidden cuts, a realistic render budget, and a data-driven sound mix.

## Core Philosophy

1. **Pilot first, scale second.** Take `ch00_cold_open` (30–60 s) through all 5 phases end-to-end before building Chapter 2. Lock the look file, mannequin, post pipeline, and per-frame render cost on the pilot.
2. **Show, don't describe.** Never describe a 3D style in prose and hope for the best. Sample real reference channels, classify shot types, and gate all animation behind side-by-side style-frame approval (**No match, no animation**).
3. **Find real things, never sculpt from scratch.** Real scans, photos, maps, and elevation data carry authentic texture. Build/collect each asset **once** in `library.blend` and **link** it into every chapter.
4. **Audio-first & data-driven.** Generate voiceover and word timestamps *before* animating; export cut/flash timestamps *before* mixing sound.

---

## House Rules (Enforce on Day 1)

Create and maintain this exact workspace layout for every documentary project:

```text
project_root/
├── TRACKER.csv          # 1 row/shot: chapter, shot, time, shot_type, assets, status (todo|still approved|rendered|final)
├── WORKFLOW.md          # Log after EVERY step: prompt, commands, outputs, duration, mistakes+fixes, user feedback verbatim + date
├── CREDITS.md           # Every model, texture, photo, SFX, and music track with URL + verified licence
├── CAST.md              # Main characters + each character's single persistent visual anchor (e.g. red tie, hat)
├── PIPELINE.md          # Shot types (A-F), target reference frames, average shot duration, pipeline rules
├── 01_research/         # facts.md, sources.md
├── 02_script/           # outline.md, ch00_cold_open/, ch01/, ...
├── 03_audio/            # ch00_cold_open/ (vo.mp3, words.json), sfx/, music/
├── 04_assets/           # archive/, library.blend, look_kit.py, maps/
├── 05_blender/          # ch00_cold_open/anim.py, ch01/anim.py, ...
├── 06_render/           # BUDGET.md, ch00_cold_open/, ch01/, ...
├── 07_post/             # post.py, post_settings.json, contact_sheets/
├── 08_final/            # film.mp4, captions.srt, description.txt, upload.md
└── versions/            # v1_no_rules.png, style_frames_sheet.png, lookbook.png
```

**Non-negotiable safety rules:**
- **Never overwrite** existing `.blend` files; work in a new file.
- **Never touch** the Blender GUI while a render is running; render headlessly via `blender -b`.
- **Every build step is a saved script** so any chapter can be rebuilt from scratch.
- **Version every revision** (`_r2`, `_r3`) so a cached/old script can never execute by mistake.
- **Never invent** a fact, number, licence, or result. Log every failure honestly.
- **Preview before final**: render low-res previews (25%–50%), get explicit user approval, then commit to full renders.

---

## 5-Phase Gated Pipeline

### Phase 1: Story, Fact-Checking & Audio-First

1. **Fact-Check First (`01_research/facts.md`, `sources.md`)**
   - Verify every person, date, place, number, and before/after event with **2+ independent sources** and URLs.
   - Tag every fact: `✅` sources agree / `⚠️` sources disagree (show disagreement + safe phrasing like *"around"*, *"reportedly"*) / `❌` don't use.
   - Include a **"Don't Use" list** of popular myths unsupported by sources, plus 10 strong visual moments and likely surviving archives.

2. **Chapter Outline (`02_script/outline.md`)**
   - Budget at **~140 spoken words/minute** (10 min ≈ 1,400 words; 15 min ≈ 2,100 words). Use only `✅` facts.
   - **Cold Open (30–60 s):** First line under 12 words: `"[PLACE, YEAR]. This [PERSON] is about to [ACTION]. For [PRICE]."` → stakes → choice → stop *before* the answer → Title.
   - **5–8 Chapters (1–2.5 min each):** Every chapter opens a new question in its first 10 seconds and answers the previous chapter's question.
   - **Retention beats:** Add a re-hook around **2:00** and another mid-film (*"but that's not the strangest part"*). Land the cold open's answer in the final chapter + 1 closing line & comment question.

3. **Chapter Script & Shot Table (`02_script/ch[N]/script.md`)**
   - Short, speakable sentences; one idea per sentence; exact verified numbers only.
   - Plan a **new visual every 6–8 seconds**; reuse places and assets across chapters. Add all shots to `TRACKER.csv`.

4. **Voiceover & Word Timings (`03_audio/ch[N]/`)**
   - Lock **one** ElevenLabs voice, model, and settings across the entire film (record them in `WORKFLOW.md`). Generate one chapter at a time (`vo.mp3`).
   - Decode with `ffmpeg` to 16 kHz mono WAV and transcribe with `faster-whisper` (`base.en`, `word_timestamps=True`) → `words.json`.
   - Diff `words.json` word-for-word against `script.md` and measure loudness against prior chapters. Insert silence via `ffmpeg` (shifting subsequent timings) wherever action needs breathing room.

---

### Phase 2: Visual Calibration ("Show, Don't Describe")

1. **No-Rules Baseline (`versions/v1_no_rules.png`)**
   - Render one hero shot with zero style rules and keep it unfixed as the "before" benchmark.

2. **Reference Study (`PIPELINE.md`)**
   - Sample 2 target documentary channels (10 long videos each × 16 evenly spaced frames between 4%–97% → 4×4 contact sheets with timestamps; skip age-gated/black frames).
   - Classify every frame (subject, light, palette, typography, camera), compute shot-type frequencies and average shot duration, and assemble a style board (1–3 target frames per type).
   - Standard archive-documentary shot taxonomy (adapt to your study):
     - **A:** Archive macro (real paper in dark, raking light, accent underline)
     - **B:** Word/number/chapter card
     - **C:** Map with glowing accent route
     - **D:** Hero object on a dark plinth
     - **E:** Miniature diorama with faceless figures
     - **F:** Cut-out archive photo standing in dark space

3. **🚧 GATE 1 — Style Frame Approval (`versions/style_frames_sheet.png`)**
   - Render **3 final-quality style frames** (3 different shot types) side-by-side with their reference frames.
   - Under each pair, write an **honest gap list** (texture, contrast, type weight, light, depth) and **exact seconds per frame**.
   - **STOP and wait for user approval.** No animation begins until style frames match references.

---

### Phase 3: Real Assets, Rigging & Unified Look Kit

Run asset downloads via Blender's Python (keep API tokens in a local file; never print them).

1. **Public-Domain Archive & Paper Kit (`04_assets/archive/`)**
   - Pull strictly **Public Domain or CC0** scans from Wikimedia Commons, Library of Congress, and open museum collections (verify licence on every source page; **4,000 px+** for macro shots). Log all in `CREDITS.md`.
   - If a historical document does not survive, create a recreation and **label it on screen** (`"Shown: recreation"`). Never fake archive as real.
   - Build a reusable `paper(scan, size)` helper in `look_kit.py`: high-contrast B&W, real paper roughness/bump (e.g. ambientCG `Paper001`), slight thickness and bend, random-walk torn edge alpha, **max ~1.5 mm displacement** (prevents dark blobs under raking light).

2. **Centralized Asset Library (`04_assets/library.blend`)**
   - Search Poly Haven (CC0) and Sketchfab (Downloadable, CC0/CC-BY only, never NonCommercial) sorted by likes. Show a **thumbnail contact sheet** for user approval before downloading.
   - Store every model once in `library.blend` with **B&W conversion inside the material** so the single accent color stays saturated. Every chapter **links** (never copies) from `library.blend`.

3. **Real Maps & Terrain (`04_assets/maps/`)**
   - Coastlines/rivers from **Natural Earth** (omit modern borders for historical stories).
   - Elevation from **AWS Terrain Tiles** (Terrarium PNGs: `height = R*256 + G + B/256 - 32768 m`), cached as a height grid (low zoom for continents, high zoom for fly-throughs).
   - Texture landscapes by slope & altitude using Poly Haven textures; draw routes as glowing accent curves (label if approximate).

4. **One Faceless Mannequin (`CAST.md`)**
   - Auto-build a **16-bone armature** from mesh measurements (hips, spine, neck, head, shoulders, elbows, wrists, legs, knees) with automatic weights; lower arms.
   - Verify local front axis with a test render and write a `face(target)` helper.
   - Author pose presets (standing, walking, looking down, hands folded, pointing, seated, head turned) using **bone directions in armature space** so they work reliably in headless Blender.

5. **Unified Look Kit (`04_assets/look_kit.py`)**
   - Central `LOOK` dict: accent color, key light color/direction, floor, grid strength, font, samples.
   - Shared helpers: `new_scene` (Cycles GPU, **Standard** view transform, slightly negative exposure, black world, **Bloom** glare), `paper`, `floor` (near-black with fading grid), glowing line/ring, 3D title, chapter card, light (hidden from camera & glossy rays), camera (high `clip_end`), render.
   - Apply a **matte imperfection pass** to all surfaces (rough, uneven roughness, fine micro-bump, no glossy lacquer).
   - Render a **Lookbook** (1 still per chapter side-by-side) to verify visual unity.

---

### Phase 4: Long Takes, Hidden Cuts, Render Budget & Post

1. **Voice-Synced Animatic (`02_script/ch[N]/`)**
   - Plan each chapter as **one continuous long take** using hidden cuts:
     - *Lightning white-out* (storms, big reveals)
     - *Tilt into black* (switching rooms/people in dark)
     - *Push into paper* (document → map/document)
     - *Fly into cloud/smoke* (map ↔ landscape)
     - *Frame-filling pass-by* (train, wall, curtain)
   - Build a scrubbable HTML animatic page synced to `words.json` with word-highlighted captions and voiceover so the user can review pacing in minutes.

2. **Chapter Animation Script (`05_blender/ch[N]/anim.py`)**
   - Architecture: `build()` once, then `render_frame(f)` with all time-varying values driven by `state(f)`.
   - Split into world segments (one camera per world) joined on full white/black/cloud frames. **Export exact cut timestamps and weather/lightning strike timestamps** to JSON for post and sound.
   - Key camera position, aim, lens, focus distance, and f-stop every frame using a **Fritsch-Carlson monotone cubic curve** (prevents Catmull-Rom overshoot). Layer subtle multi-sine operator drift and short impact shakes.

3. **🚧 GATE 2 — Approval Stills Sheet**
   - Render 1 still per story beat at 50% resolution (final samples) → pass through `post.py` → numbered contact sheet with honest issue notes and **seconds per frame**.
   - Iterate only on flagged shots until all chapter shots are marked `still approved` in `TRACKER.csv`.

4. **🚧 GATE 3 — Render Budget (`06_render/BUDGET.md`)**
   - Calculate: `frames (24 fps) × measured sec/frame = total hours & nights` across the whole film (15 min = 21,600 frames).
   - If over target nights, propose cheapest-first optimizations *before* changing anything: EEVEE for simple shots (cards/paper/maps), lower samples + GPU denoise, lower volume quality, 2D pans on archive photos, longer holds, shot reuse.

5. **Headless Overnight Render Queue (`06_render/`)**
   - Run `blender -b <file>.blend --python render.py` (never in GUI).
   - Render only the **2.39:1 active band** (post adds letterbox bars); cap textures at **2048 px**; enable **Persistent Data**, **GPU Denoise**, **Adaptive Sampling**, and **Motion Blur**.
   - Skip existing frames on disk for crash-resumability; write a live status file (chapter, frame, s/frame, film ETA); monitor free RAM and kill helper workers first if memory runs low.

6. **Unified Post-Processing (`07_post/post.py`)**
   - **One `post_settings.json` for the entire film** (no per-chapter grade tweaks): B&W except accent color, subtle split tone (cool shadows, warm highlights), vignette, highlight bloom, mild edge chromatic aberration, gate weave, shadow film grain, 2.39:1 bars.
   - Composite cut flash/black frames, clean modern typography cards (soft shadow, no glow), and 3D-pinned screen labels.
   - QA every finished chapter on **0.25 s interval contact sheets** before sign-off.

---

### Phase 5: Data-Driven Sound Mix & Final Master

1. **Event-Driven Sound List (`03_audio/`)**
   - Parse `anim.py` + exported cut/strike JSONs to list every timed event.
   - Four layers: **Voice** (`-14 LUFS`), **Hits** (`-20 LUFS`), **Music** (`-28 LUFS`, build lands on chapter turning point), **Beds** (`-28 LUFS`, one consistent ambient world per location, reused on return).
   - Source free CC0 SFX/music (Freesound CC0, Pixabay), present links + durations for user approval before downloading, and log in `CREDITS.md`.

2. **Peak-Aligned Python Mix (`mix.py`, `numpy + ffmpeg`, 48 kHz)**
   - Implement `put(stem, sound, time, gain, start, length, fades, align)` supporting **peak alignment** (aligning a sound's loudest transient—e.g. thunder crack—to the exact visual event frame, not file start).
   - **Voice-driven ducking:** music `-7 dB`, beds `-5 dB`, long tails `-3 dB` (`80 ms` attack, `400 ms` release).
   - Export separate stems alongside the chapter mix and print per-stem LUFS. Remind user to do one human listening pass on headphones and phone speaker.

3. **Assemble, Master & Upload Package (`08_final/`)**
   - Join chapters in order with **0.5 s audio crossfades** at chapter joins.
   - **Master the entire film once** (never chapter-by-chapter) to **`-14 LUFS`** with a **`-1 dBTP`** true-peak limiter (measure → adjust → verify).
   - Export `08_final/film.mp4` (H.264, `crf 18`) and inspect all chapter joins on a contact sheet.
   - Generate `captions.srt` (from shifted `words.json`), `description.txt` (2-line hook, `0:00`-anchored YouTube chapters, `sources.md`, `CREDITS.md`), and `upload.md` (title options, tags, honest AI voice disclosure).

---

## Blender 5 & Production Pitfall Guardrails

| Symptom | Root Cause | Mandatory Fix |
| --- | --- | --- |
| Milky veil over every frame | Blender 5 Glare defaults to `Streaks` | Set Glare node to `Bloom` on Day 1 |
| Black floor renders grey | `AgX` view transform lifts blacks | Use `Standard` view transform + slight negative exposure |
| Distant geometry disappears | Camera `clip_end` defaults to 100 m | Raise `clip_end` in `look_kit.py` camera helper |
| Camera overshoots subject | Catmull-Rom interpolation | Use Fritsch-Carlson monotone cubic curve |
| Characters face wrong direction | Assumed local forward axis | Test-render axis + use `face()` helper |
| White blobs in reflections | Area/point lights visible to rays | Hide lights from camera and glossy rays |
| Plastic/CG look | Low roughness / clearcoat | Global matte pass (high uneven roughness + fine bump) |
| Chapter 4 ≠ Chapter 1 look | Per-chapter light/grade tweaks | Single `look_kit.py` + single `post_settings.json` |
| OOM crashes during render | Uncapped textures + copied assets | Cap textures at 2048 px, link `library.blend`, 1 chapter/process |
| Audio clicks/jumps at chapter joins | Hard cuts & per-chapter mastering | 0.5 s crossfades on beds/music + single full-film `-14 LUFS` master |
