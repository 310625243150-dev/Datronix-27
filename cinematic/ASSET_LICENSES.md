# DATRONIX '27 — Anatomical & Procedural Asset Licensing Audit

## 1. Current Production Brain Asset Provenance (`PEND-010 RESOLVED`)
- **Deployable Geometry Files:**
  - [public/assets/brain/neural-brain-procedural-v1.json](../public/assets/brain/neural-brain-procedural-v1.json) (`3,079,313` bytes; `version: 6`)
  - [public/assets/brain/neural-brain-procedural-shell-v1.json](../public/assets/brain/neural-brain-procedural-shell-v1.json) (`854,997` bytes; `51,200` triangles)
  - Generator script: [scripts/build-brain-assets.mjs](../scripts/build-brain-assets.mjs) (deterministic procedural seed: `27022027`)
- **Generation Methodology:** 100% clean-room algorithmic synthesis in JavaScript (`buildIcosphere` order 5 cerebral + order 4 cerebellar subdivisions, neuroanatomically proportioned frontal/parietal/occipital/temporal sculpting, deep interhemispheric & oblique Sylvian clefts, tentorial cerebellar shelf, 3D domain-warped Worley/Voronoi `F2-F1` cellular + serpentine cortical folding `evaluateCorticalFolds`, fine cerebellar folia, continuous `RK2` `N × ∇sulc` cortical-contour streamlines + Catmull-Rom refinement, corpus callosum bridges, deep thalamocortical tracts, volumetric interior nodes, and 14×3 braided data ribbons). Zero external anatomical scans, vertices, topology, or sulcal datasets are read or redistributed.
- **Deployable Asset License:** MIT / Original DATRONIX '27 Project Authorship — suitable for public web deployment, paid symposium registrations, and corporate sponsor visibility without third-party academic-only dataset encumbrances.

## 2. Historical FreeSurfer Removal & Git Repository History Audit
- **Removed Prototype Derivatives:** Earlier prototype assets derived from FreeSurfer `fsaverage5` (`neural-brain-v3.json` and `neural-brain-shell-v1.json`) and all GIfTI/Nilearn parsing logic have been completely deleted from deployable `public/assets/brain/`, `scripts/build-brain-assets.mjs`, and `cinematic/scene-manifest.json` production inputs.
- **Retained Historical Attribution Notice (Mandatory):** Pre-resolution local checkpoint commit `87b267f` (*checkpoint: Gate A1.1 Final Calibration approved baseline (before PEND-010)*) and earlier visual review screenshots preserve historical prototypes derived from FreeSurfer `fsaverage5` (Bruce Fischl, Martin I. Sereno, Roger B. H. Tootell, and Anders M. Dale, 1999, *"High-resolution intersubject averaging and a coordinate system for the cortical surface"*, Human Brain Mapping, 8(4), 272–284; FreeSurfer Software License Agreement, The General Hospital Corporation / MGH; distributed via Nilearn BSD-3-Clause).
- **Mandatory Pre-Push Action Before Public Git Remote:** Because local Git commit `87b267f` precedes the FreeSurfer removal commit, `git filter-repo` or an orphan clean-branch squash (`git checkout --orphan main-clean`) **must** be executed prior to pushing the Git history to any public remote repository. Note that deployable builds (`src/`, `public/`, `.next/`, `cinematic/`) already contain zero FreeSurfer assets.

## 3. Third-Party Software & Brand Assets
- Next.js, React, Three.js, `@react-three/fiber`, `@react-three/drei`, GSAP, Lenis, Framer Motion, Lucide Icons: MIT / permissive open-source licenses.
- Official Branding Assets: Owner-supplied `public/assets/branding/datronix-logo.png` and `datronix-icon.png` (all rights reserved to DATRONIX '27 / Easwari Engineering College). Temporary navbar emblem placeholder [datronix-emblem-placeholder.svg](../public/assets/branding/datronix-emblem-placeholder.svg) remains flagged under `PEND-004`.
