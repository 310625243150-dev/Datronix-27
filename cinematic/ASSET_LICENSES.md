# DATRONIX '27 — Anatomical & Media Asset Licensing Audit

## 1. Original Anatomical Surface Source
- **Dataset:** FreeSurfer `fsaverage5` cortical pial surface (`pial_left.gii.gz`, `pial_right.gii.gz`) and sulcal depth scalars (`sulc_left.gii.gz`, `sulc_right.gii.gz`).
- **Original Authors & Citation:** Bruce Fischl, Martin I. Sereno, Roger B. H. Tootell, and Anders M. Dale (1999), *"High-resolution intersubject averaging and a coordinate system for the cortical surface"*, Human Brain Mapping, 8(4), 272–284.
- **Distribution Source Used:** `nilearn` (`nilearn/datasets/data/fsaverage5`), version `main`.

## 2. Dataset License & Redistribution Terms
- **Important Distinction:** Nilearn's Python library code is distributed under the **BSD-3-Clause License**, which does **not** automatically override upstream anatomical template terms.
- **Upstream Dataset License:** The `fsaverage` template files originate from **FreeSurfer** (The General Hospital Corporation, d/b/a Massachusetts General Hospital / MGH) and are governed by the **FreeSurfer Software License Agreement** (academic, educational, and non-commercial research permission; commercial product redistribution requires separate MGH clearance). Related Nilearn Zenodo surface polymesh releases (`doi:10.5281/zenodo.24502511`) carry `CC BY 4.0`.
- **Symposium Scope & Unresolved Release Review:** DATRONIX '27 is a college technical symposium hosted by the Department of Artificial Intelligence and Data Science, Easwari Engineering College. However, because the public event may involve **participant registration fees and corporate sponsorships**, whether collected fees or public sponsor visibility stay strictly within MGH's non-commercial educational scope remains **unresolved until confirmed by legal/MGH review**.
- **Release Blocker / Mitigation Path:** Flagged as `PEND-010` in `DECISIONS.md`. Before launching public paid registrations or sponsor branding on production, either secure written MGH confirmation/clearance or regenerate `neural-brain-v3.json` and `neural-brain-shell-v1.json` from a clean-room procedural ellipsoidal neural manifold (zero third-party anatomical surface dependency).

## 3. Mandatory Attribution & Modification Notices
All copies and derivative visual assets retain:
1. Copyright & license notice in [public/assets/brain/LICENSE.txt](../public/assets/brain/LICENSE.txt).
2. Citation to Fischl et al. (1999) and acknowledgment of FreeSurfer / MGH and Nilearn.
3. Explicit marking that the JSON meshes below are **modified derivatives** (re-centered, rescaled, Y-up transformed, and sampled into spline neural filaments), not the original FreeSurfer distribution.

## 4. Generated Derivative Assets
- `public/assets/brain/neural-brain-v3.json` — Derived cortical spline filaments, synaptic hubs, cortical node subset, and flowing particle current control paths.
- `public/assets/brain/neural-brain-shell-v1.json` — Derived triangle indices for internal depth-only occlusion.
- `scripts/build-brain-assets.mjs` — Reproducible build script generating the derivative assets.

## 5. Third-Party Software Dependencies
- Next.js, React, Three.js, `@react-three/fiber`, `@react-three/drei`, GSAP, Lenis, Framer Motion, Lucide Icons (MIT / permissive open-source licenses).
- Official Branding Assets: Owner-supplied `public/assets/branding/datronix-logo.png` and `datronix-icon.png` (all rights reserved to DATRONIX '27 / Easwari Engineering College).
- No stock footage, unlicensed 3D models, or unlicensed audio tracks are used anywhere in the repository.
