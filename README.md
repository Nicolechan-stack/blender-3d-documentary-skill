# Blender 3D Documentary Skill (`blender-3d-documentary`)

> **An agent skill for producing 10–15 minute 3D archive-style documentaries in Blender 4.5 / 5.x** — complete with fact-checking, chapter question-chain outlines, visual calibration gates, real public-domain archives, Poly Haven CC0 assets, Fritsch-Carlson long-take cameras, render budgeting, unified cinema grading, and peak-aligned 4-stem audio mixing.
>
> 一套面向 AI Agent（Antigravity / Claude Code / Cursor 等）的 **Blender 3D 档案风纪录片工业化制作 Skill**，覆盖从选题核查、章节问题链、参考帧门禁、真实公版档案与 CC0 资产、长镜头隐藏剪辑、渲染预算表、统一电影级调色到峰值对齐 4 轨混音的完整流水线。

---

## Pilot Showcase (*The Empty Wall — Paris, 1911*)

Built end-to-end with this Skill in Blender 4.5 LTS (Apple Silicon Metal GPU) + real Wikimedia Commons Public Domain 1911 archives + Poly Haven CC0 museum scans + ElevenLabs (`Brian`, `/with-timestamps`) + Python/ffmpeg peak-aligned 4-stem mix (`-14.5 LUFS / -1.2 dBTP`):

[![Watch the full 1080p narrated pilot (MP4, 12 MB)](./assets/pilot_preview.gif)](https://github.com/Nicolechan-stack/blender-3d-documentary-skill/releases/download/v1.0.0/the-empty-wall-1911-pilot.mp4)

> **🎬 [Watch / Download Full 1080p Pilot with ElevenLabs Narration & 4-Stem Sound Mix (`v1.0.0` Release, 12 MB)](https://github.com/Nicolechan-stack/blender-3d-documentary-skill/releases/download/v1.0.0/the-empty-wall-1911-pilot.mp4)**

### 1. Gate 1 Visual Calibration (Before vs. Real Assets + Cinema Post)
![Gate 1 Visual Calibration](./assets/gate1_style_frames_r2.png)

### 2. Final Film QA Contact Sheet (`1920×1080`, 2.39:1, 24 fps)
![Final Film QA Contact Sheet](./assets/ch00_final_qa.png)

---

## Quick Install / 快速安装

### Antigravity (Global Skill)
```bash
mkdir -p ~/.gemini/config/skills/blender-3d-documentary
curl -sL https://raw.githubusercontent.com/Nicolechan-stack/blender-3d-documentary-skill/main/SKILL.md \
  -o ~/.gemini/config/skills/blender-3d-documentary/SKILL.md
```

### Claude Code / Workspace-Local Skill
```bash
mkdir -p .agents/skills/blender-3d-documentary
curl -sL https://raw.githubusercontent.com/Nicolechan-stack/blender-3d-documentary-skill/main/SKILL.md \
  -o .agents/skills/blender-3d-documentary/SKILL.md
```

---

## 5-Phase Gated Pipeline

| Phase | What It Produces | Hard Gate / Guardrail |
| --- | --- | --- |
| **1. Story & Audio-First** | `facts.md` (2+ sources, ✅/⚠️/❌), `outline.md` (question chain), chapter scripts, ElevenLabs VO + `words.json` | Lock one voice/model/settings across all chapters; verify exact word timestamps before animating |
| **2. Visual Calibration** | `v1_no_rules.png` baseline, Reference Study (`PIPELINE.md`), 3 final-quality style frames | **Gate 1 (`No match, no animation`)**: side-by-side comparison + honest gap list + measured sec/frame |
| **3. Real Assets & Look Kit** | Public-domain archives (`paper()`), Poly Haven/Sketchfab CC0 library (`library.blend`), Natural Earth + AWS Terrain maps, single `look_kit.py` | **Find, don't sculpt.** B&W inside materials so one accent color survives; `Standard` view + `Bloom` glare |
| **4. Long Takes, Budget & Post** | Voice-synced HTML animatic, Fritsch-Carlson camera scripts, `BUDGET.md`, headless `blender -b` render queue, unified `post.py` | **Gate 2 (Approval Stills)** & **Gate 3 (Render Budget)** before overnight batch rendering |
| **5. Peak-Aligned Mix & Master** | 4 stems (`Voice -14`, `Hits -20`, `Music/Beds -28` LUFS), voice-driven ducking, single full-film `-14 LUFS / -1 dBTP` master | Align sound **transient peaks** (not file starts) to exported cut/flash timestamps |

---

## Repository Contents

- [`SKILL.md`](./SKILL.md) — Complete agent skill specification (frontmatter, house rules, 5-phase gated pipeline, Blender 5 pitfall checklist).
- [`templates/TRACKER.csv`](./templates/TRACKER.csv) — Shot-by-shot production tracker template.
- [`templates/outline-template.md`](./templates/outline-template.md) — 10–15 minute chapter question-chain outline template.
- [`examples/look_kit.py`](./examples/look_kit.py) — Unified Blender Cycles GPU Look Kit (`Standard` view, `FOG_GLOW` Bloom, `paper()` archival shader, matte surfaces).
- [`examples/post.py`](./examples/post.py) — Unified cinema grade (cool-shadow/warm-highlight split tone, vignette, shadow grain, edge chromatic aberration).
- [`examples/mix_ch00.py`](./examples/mix_ch00.py) — Peak-aligned 4-stem Python/ffmpeg mixer with voice-driven sidechain ducking and `-14 LUFS` mastering.
- [`examples/gen_elevenlabs_vo.py`](./examples/gen_elevenlabs_vo.py) — ElevenLabs `/with-timestamps` narrator generator (reads `ELEVENLABS_API_KEY` env var or `03_audio/.elevenlabs_key`).

---

## Credits & Acknowledgments / 致谢

Special thanks to the original creator and workflow guide that inspired this skill:

- **Original X Post & Author:** [@tryahdd](https://x.com/tryahdd) — [Original Thread on X](https://x.com/tryahdd/status/2129344007884980644)
- **Original Workflow Guide (Kreelux):** [*How To Make 3D Documentaries with CLAUDE (FREE Workflow)*](https://kreelux.com/resources/claude-3d-documentary-free-workflow)

特别感谢原作者 [@tryahdd](https://x.com/tryahdd) 在 [X 原帖](https://x.com/tryahdd/status/2129344007884980644) 与 [Kreelux 完整教程](https://kreelux.com/resources/claude-3d-documentary-free-workflow) 中开源分享的 3D 纪录片制作方法论。

Pilot showcase assets are Public Domain (Wikimedia Commons) and CC0 (Poly Haven: `marble_bust_01`, `fancy_picture_frame_01`, `herringbone_parquet`, `grey_plaster_02`).

## License

[MIT](./LICENSE)
