# DATRONIX '27 — Anatomical & Procedural Asset Licensing Audit

## 1. Current Anatomical Sculpt, Gate R2 Look-Dev & Production Assets (`Gate R2 Ready` / `PEND-010 RESOLVED`)
- **Gate R1/R2 Master Blender Anatomical Sculpt (`cinematic/build_anatomical_brain.py`):**
  - Clean-room 5-part watertight mesh builder (`CerebralHemisphere_Left`, `Cerebellum_Left`, `Cerebellum_Right`, `CerebralHemisphere_Right`, `Brainstem_Pons_Medulla`) generated deterministically inside Blender 5.3.0 (`seed: 27022027`; `628,522` evaluated vertices, `628,512` evaluated polygons, `boundingBoxBlender`: `1.6564 x 2.1621 x 1.7889`; exports `CorticalSulc` point attribute; stats recorded in [anatomical_brain_r1_stats.json](./anatomical_brain_r1_stats.json)).
  - **Generation Methodology:** Zero third-party anatomical scans, MRI templates, FreeSurfer data, or ShareAlike meshes. Uses geodesic sphere subdivision + mathematical frontal/parietal/occipital/temporal lobe sculpting, meandering Sylvian fissure, zero-bias Murray Activation-Inhibition Turing cortical folding, asymmetric horizontal/primary cerebellar fissures with warped folia, and curved pons/medulla brainstem modeling.
- **Gate R2 Six-Layer Cycles Look-Dev Builder (`cinematic/build_gate_r2_lookdev.py`):**
  - 100% original Python procedural Cycles look-dev, shader node-graph, NURBS optical fiber growth (`BVHTree`), instanced bokeh/sparkle volume, and AgX compositor assembly (`MIT / Original DATRONIX '27 Project Authorship`). Uses zero external HDRIs, stock textures, or external 3D models.
  - **External Dataset Rejection Record:** Verified **FreeSurfer (`fsaverage`)** (MGH non-commercial) and **BodyParts3D (DBCLS)** (**CC-BY-SA 2.1 Japan** copyleft ShareAlike + attribution) are incompatible with clean unrestricted commercial/symposium licensing, confirming original clean-room synthesis as the compliant choice.
  - **Master Sculpt & Look-Dev License:** MIT / Original DATRONIX '27 Project Authorship.
- **Current WebGL Procedural Assets (Preserved at Checkpoint `22aa172` pending Gate R3):**
  - [public/assets/brain/neural-brain-procedural-v1.json](../public/assets/brain/neural-brain-procedural-v1.json) (`3,079,313` bytes; `version: 6`)
  - [public/assets/brain/neural-brain-procedural-shell-v1.json](../public/assets/brain/neural-brain-procedural-shell-v1.json) (`854,997` bytes; `51,200` triangles)
  - Generator script: [scripts/build-brain-assets.mjs](../scripts/build-brain-assets.mjs) (deterministic seed: `27022027`)
- **Deployable Asset License:** MIT / Original DATRONIX '27 Project Authorship — suitable for public web deployment, paid symposium registrations, and corporate sponsor visibility without third-party academic or ShareAlike encumbrances.

## 2. Historical FreeSurfer Removal & Git Repository History Audit
- **Removed Prototype Derivatives:** Earlier prototype assets derived from FreeSurfer `fsaverage5` (`neural-brain-v3.json` and `neural-brain-shell-v1.json`) and all GIfTI/Nilearn parsing logic have been completely deleted from deployable `public/assets/brain/`, `scripts/build-brain-assets.mjs`, and `cinematic/scene-manifest.json` production inputs.
- **Retained Historical Attribution Notice (Mandatory):** Pre-resolution local checkpoint commit `87b267f` (*checkpoint: Gate A1.1 Final Calibration approved baseline (before PEND-010)*) and earlier visual review screenshots preserve historical prototypes derived from FreeSurfer `fsaverage5` (Bruce Fischl, Martin I. Sereno, Roger B. H. Tootell, and Anders M. Dale, 1999, *"High-resolution intersubject averaging and a coordinate system for the cortical surface"*, Human Brain Mapping, 8(4), 272–284; FreeSurfer Software License Agreement, The General Hospital Corporation / MGH; distributed via Nilearn BSD-3-Clause).
- **Mandatory Pre-Push Action Before Public Git Remote:** Because local Git commit `87b267f` precedes the FreeSurfer removal commit, `git filter-repo` or an orphan clean-branch squash (`git checkout --orphan main-clean`) **must** be executed prior to pushing the Git history to any public remote repository. Note that deployable builds (`src/`, `public/`, `.next/`, `cinematic/`) already contain zero FreeSurfer assets.

## 3. Third-Party Software & Brand Assets
- Next.js, React, Three.js, `@react-three/fiber`, `@react-three/drei`, GSAP, Lenis, Framer Motion, Lucide Icons: MIT / permissive open-source licenses.
- Official Branding Assets: Owner-supplied `public/assets/branding/datronix-logo.png` and `datronix-icon.png` (all rights reserved to DATRONIX '27 / Easwari Engineering College). Temporary navbar emblem placeholder [datronix-emblem-placeholder.svg](../public/assets/branding/datronix-emblem-placeholder.svg) remains flagged under `PEND-004`.
