---
name: scene-clip-analyzer
description: Automated scene-boundary detection, audio energy peak analysis, safe-zone proportion audit, and 100-point viral clip scoring rubric for vertical 9:16 Facebook Reels / TikTok / YouTube Shorts (1080x1920). Distilled from PySceneDetect, viral-clip-finder (100-pt rubric), and video-edit-skill (safe-zone & upscale rules).
---

# Scene & Viral Clip Analyzer (`scene-clip-analyzer`)

Use this skill whenever selecting, analyzing, framing, or upgrading short-form vertical Reels (`1080×1920`, 30fps, 15–21s growth target).

## 1. Automated Technical Analysis (`scene_analyzer.py`)
Run `scene_analyzer.py` on every candidate video segment BEFORE editing:
- **Scene Boundaries:** FFmpeg `select='gt(scene,0.28)',showinfo` to detect hard camera cuts so clips start/end cleanly and B-roll cuts never leave 2-frame flashes.
- **Audio Energy Peaks (RMS/dB):** Detects volume spikes (shouting, laughter, punchlines, emphatic words) to align **punch-zooms**, **pop-up stamps**, and **SFX hits** on the exact beat — never arbitrary timestamps.
- **Silence Gaps (`silencedetect`):** Ensures the final cut ends strictly in a real silence gap **+0.35s tail** (`afade=t=out`) so zero spoken words are ever cut off.
- **Word-Level Transcript (`faster-whisper`):** Extracts exact Thai phrase timing for punchline captions and verifies 0.0–1.5s hook clarity.

## 2. 100-Point Viral Clip Scoring Rubric
Rank all candidate 15–21s windows before rendering:
1. **0–3s Hook Power (25 pts):** Provocative question, absurd confession, instant conflict, or pattern interrupt in the first sentence.
2. **Payoff / Twist / Punchline (25 pts):** Laugh-out-loud, savage comeback, or jaw-dropping reveal before the 21s mark.
3. **Self-Containment (20 pts):** Fully understandable with ZERO prior context.
4. **Visual HD & Split-Screen Potential (20 pts):** Crisp native resolution for BOTH panels (**upscale factor ≤ 1.6x**); 100% DIFFERENT topic-matched B-roll for bottom panel; zero TV borders/pillarboxes.
5. **Clean Audio Ending (10 pts):** Ends naturally on a complete sentence with `0.35–0.5s` fade tail.

## 3. Pro Vertical Proportion & Safe-Zone Contract (`1080×1920`)
- **Canvas:** `1080×1920`, 30fps, H.264 `yuv420p`, `crf 19-20`, AAC `160k` stereo, `-movflags +faststart`.
- **2-Panel Split Ratio:** Top `1080×864` (45%, speaker) / Bottom `1080×1056` (55%, DIFFERENT topic-matched B-roll) separated by a **clean 6px accent seam bar** with soft shadow (never a jagged hard edge).
- **Upscale Guardrail:** Never crop a source box smaller than `675×540` for Top or `675×660` for Bottom (**max 1.6x upscale**). If a source box is smaller, pick a wider angle or a higher-resolution clip!
- **Platform Safe Zone (clear of FB/TikTok/IG UI):**
  - Top margin: subtle `Cr.` plain white outlined text at `y=48..88` (no dark pill box), keep main headlines/faces below `y=150`.
  - Bottom margin: **NO critical headline/caption text below `y=1470`** (keeps clear of caption bar, progress bar, and handle overlay).
  - Right margin: keep text inside `x≤960` below `y=1150` (clears Like/Comment/Share column).
  - Pop-up stamps sit centered on the seam zone (`y=820..900`) — never covering the speaker's eyes or mouth.

## 4. Pro Editing & Motion Polish Checklist
- **0.00–1.35s Cold-Open:** Dynamic zoom-in (`1.00 → 1.15`, smooth ease-out) + crisp 3-line headline (White / Accent Orange `#FF8C1A` / White) centered strictly inside `y=1080..1440` (above the `y=1470` UI zone!) over a soft gradient scrim.
- **Transition (1.24–1.50s):** Alpha-eased warm-white flash (never a harsh flat block) + `camera_shutter.mp3` + `whoosh_pop.mp3`.
- **Kinetic Pop-Up Stamps:** Scale-bounce entrance (`0.82 → 1.06 → 1.00` over ~0.18s) + smooth fade-out — synced strictly to audio energy peaks / punchline words!
- **Color & Sharpness Cohesion:** Unified grade across Top & Bottom (`eq=contrast=1.06:saturation=1.10:brightness=0.01`, gentle `unsharp=5:5:0.45:5:5:0.0` only when upscaled >1.15x) so mismatched cameras feel like one broadcast.
- **Audio Mix:** Dialogue normalized & loud (`-14 LUFS` target via `loudnorm=I=-14:TP=-1.5:LRA=11`), real online SFX balanced at `-8dB` to `-14dB` relative to voice (never drowning out speech!), `alimiter=limit=0.95`.
