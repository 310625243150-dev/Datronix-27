# DATRONIX '27 — The Awakening (Gate B1) Sound Design Cue Sheet

- **Title:** The Awakening (*Genesis of Intelligence*)
- **Duration:** `7.50 seconds` (`180 frames @ 24 FPS` preview / `225 frames @ 30 FPS` Gate B2 target)
- **Delivery Policy:** Separate optional audio track; **muted/silent by default** on website load. Future Gate C playback requires explicit user interaction (`muted` / opt-in audio control). Zero audio baked into `09-desktop-cinematic-preview.mp4` or `10-mobile-cinematic-preview.mp4`.
- **Optional Audio Preview:** [awakening-preview-audio.wav](./awakening-preview-audio.wav) (local-only `.wav` excluded from Git via `.gitignore`; `48 kHz` 16-bit PCM stereo, `-16 LUFS` normalized).

## Five-Act Timecode Cue Breakdown

| Act | Timecode | Frame (`24 fps`) | Visual Event | Sound Design Specification | Synthesis / Provenance |
| :--- | :---: | :---: | :--- | :--- | :--- |
| **I — The Spark** | `0.00–1.00s` | `1–24` | Macro obsidian dark; single champagne spark ignites & flickers | Soft sub-bass heart-like pulse (`48 Hz -> 42 Hz` envelope) + delicate high crystalline ping (`2160 Hz` pure sine harmonic with `0.85s` exponential tail) | Original clean-room Python DSP (`cinematic/build_gate_b1_deliverables.py`) |
| **II — Convergence** | `1.00–2.40s` | `25–58` | Golden particle streams spiral inward; crimson mist rises | Rising granular shimmer swell (band-limited warm harmonic fifths `110 Hz / 165 Hz / 330 Hz` sweeping upward with gentle spatial stereo pan) | Original clean-room Python DSP |
| **III — Formation** | `2.40–3.80s` | `59–91` | Geodesic trunks, cortical glass, microfibers, hubs & brainstem reveal in sequence | Subtle micro-electrical crackle textures + emerging minor-ninth glass pad (`A2 + E3 + B3 + C#4`) building tension cleanly without harsh transients | Original clean-room Python DSP |
| **IV — Awakening** | `3.80–5.50s` | `92–132` | Coordinated chain-reaction synaptic climax + full-viewport current expansion | Restrained low-end sub drop (`55 Hz -> 36 Hz` @ `t=3.85s`, zero clipping) + warm radiant brass-glass harmonic chordswell (`A2/E3/A3/E4`) | Original clean-room Python DSP |
| **V — Revelation** | `5.50–7.50s` | `133–180` | Camera settles smoothly into approved Gate R3 WebGL composition | Clean metallic resonance shimmer tail (`440 Hz / 880 Hz / 1320 Hz`) decaying smoothly into complete digital silence (`-96 dBFS`) by `7.50s` | Original clean-room Python DSP |

## Provenance & Licensing
- **Authoring Method:** 100% original mathematical synthesis generated locally (`numpy` + `wave`), containing zero copyrighted recordings, zero third-party sample packs, and zero external audio dependencies.
- **License:** MIT / Original DATRONIX '27 Project Authorship.

- **Gate B1.1 Audit Note:** Verified Act IV climax window (`3.85–5.20s`, peak illumination ~`4.90s`) remains aligned with the `3.85s` low-end sub drop and harmonic chord swell; no re-synthesis required.