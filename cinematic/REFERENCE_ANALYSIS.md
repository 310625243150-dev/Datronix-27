# DATRONIX '27 — Reference Image Analysis & Gate R1 Architecture

**Primary Visual Reference:** [neural-brain-target.png](./references/neural-brain-target.png)  
**Baseline Preserved:** Local Git checkpoint `22aa172` (plus pre-replacement checkpoints `1ef7cd3` and `87b267f`)

---

## 1. Visual Inspection of `neural-brain-target.png`

### A. Silhouette, Proportions & Camera Framing
- **Orientation & Perspective:** Classic **left-facing three-quarter lateral view** (slightly turned toward the viewer anteriorly so the orbital frontal pole sits cleanly on the left, the rounded occipital pole sits on the right, and the inferior right/far cerebral hemisphere and right cerebellar lobe peek behind the brainstem for deep 3D parallax). Mild telephoto portrait lens compression (`~50–65mm` equivalent) avoids wide-angle distortion.
- **Cranial Lobe Proportions:**
  - **Frontal Lobe (Left):** Smoothly domed forehead rising from a tucked orbital base (`~38%` of A-P span) with distinct superior, middle, and inferior frontal gyral ribbons.
  - **Parietal Crown (Top-Center):** Tall convex upper arch peaking slightly posterior to mid-axis, crossed obliquely by a visible central sulcus transition.
  - **Temporal Lobe (Lower Left-Center):** Prominent elongated rounded thumb projecting anteriorly and inferiorly beneath a crisp, deep diagonal **Sylvian (Lateral) Fissure** cavity; three roughly longitudinal superior/middle/inferior temporal gyri sweep smoothly toward the temporal pole.
  - **Occipital Lobe (Right-Rear):** Cleanly rounded posterior pole curving smoothly downward onto a sharp **tentorial shelf** that cradles the cerebellum underneath.
- **Cerebellum & Brainstem (Lower Right-Center):**
  - **Cerebellum:** Unmistakable plump ovoid bilateral cerebellar hemispheres with crisp, densely packed concentric horizontal **folia pleats**, visually separated from the overlapping occipital lobe by a distinct shadow recess.
  - **Brainstem:** Tapered **pons** belly and descending **medulla oblongata** column emerging ventrally just anterior to the cerebellum, angling downward and slightly posteriorly (`~18°–22°` rake) while gradually narrowing into longitudinal glowing tract bundles.

### B. Cortical Fold Morphology (Why Volumetric Anatomy Matters)
- Unlike polygonal Voronoi ridges or wireframe cages, the reference brain exhibits **plump, smoothly rounded, bulbous gyral cushions** (`~25–35` recognizable serpentine convolutions across each lateral aspect) separated by **narrow, dark, recessed U/V-shaped sulcal fissures**.
- Notice the **natural asymmetry** and undulating branching: gyri bifurcate, weave, and tuck softly into sulci rather than forming uniform straight sine grooves or spiky triangles.

### C. Depth Between Front & Rear Hemispheres
- The brain is NOT an opaque solid mass and NOT an empty hollow wireframe ball.
- Each gyrus behaves like a **translucent, deep obsidian-burgundy sculptural body (`Layer 1`)** whose curved crowns catch amber-gold Fresnel sheen while deep sulcal valleys and interior crevices hold near-black shadow (`#0D0809`–`#241015`), allowing recessed glowing structures from the far hemisphere, sub-cortical hubs, and descending brainstem tracts to shimmer faintly through the volume.

### D. Six-Layer Neural Fiber, Hub, Particle & Environment Structure
- **Neural Fibers (`Layers 2 & 3`):**
  - Thick, tapered **primary luminous amber-gold optical strands** (`#D4AF37` → `#FFB347` → `#FFC65C`) stream cleanly along gyral surfaces and arcuate tracts, bridging between major hubs.
  - Spaces between primary tracts are filled by thousands of hair-thin **secondary branching microfilaments** hugging cortical fold contours so zero barren gaps or random straight chords exist.
- **Synaptic Energy Hubs (`Layer 5`):**
  - Approximately `35–55` dominant star-like convergence junctions distributed naturally across gyral/sulcal intersections across the frontal, parietal, temporal, occipital, and brainstem borders — each featuring a tiny concentrated **champagne/ivory core (`#F5E6B8` / `#FFF5ED`)**, radial star diffraction glints, warm amber halo (`#FFB347`), and 6–10 converging fibers.
- **Volumetric Golden Particles (`Layer 4`):**
  - Fine glittering micro-specks dusted through both cortical volume and deep sulcal troughs plus sparse floating data dust outside the silhouette, giving intricate sparkle and scale without washing curves into white bloom.
- **Cerebellum & Brainstem Treatment (`Layer 6`):**
  - Cerebellum glows with tightly spaced, parallel curved folia filaments and a translucent outer halo; the brainstem carries tightly bundled **longitudinal descending optical cords** fanning upward into deep sub-cortical chambers.
- **Background Data Streams:**
  - Sweeping S-curved multi-strand data ribbons (`4–8` parallel fine tracks per bundle with elongated glowing data packets) enter seamlessly from the dark crimson-left void into the frontal/temporal base and exit gracefully off the occipital/cerebellar right margin.
- **Color & Dynamic Range:**
  - Dominant palette is **rich amber & dark antique gold (`#8C4208` – `#D4AF37` – `#FFB347`)** over deep **obsidian-burgundy (`#0D0809` – `#241015`)** and restrained **Imperial Crimson (`#9B1B30`)** atmospheric glow. Pure white-ivory (`#FFF5ED`) is strictly reserved for compact synaptic cores and sparse traveling impulse heads — avoiding fullscreen washed-out white bloom.

---

## 2. Root Causes of Previous Procedural V2 Visual Failure (`22aa172`)

1. **Invisible Depth Shell Instead of Sculpted Obsidian/Burgundy Volume:** `createCorticalShellMaterial()` rendered `colorWrite: false`, removing all curved 3D gyral light/shadow cues. Without dark glossy cortical fold shading behind fibers, the mesh devolved into a hollow wire cage.
2. **Vertex-Starved Raw Icosphere (`25,608` verts total):** `buildIcosphere(5)` (`~10.2k` verts per cerebral hemisphere) lacked triangle density for narrow recessed sulcal trenches paired with plump serpentine gyri, forcing broad flat pillows and visible facet transitions under close inspection.
3. **Absent Brainstem & Under-Sculpted Cerebellar Tentorium:** `22aa172` omitted the pons/medulla brainstem entirely and tucked its cerebellum too shallowly inside the temporal silhouette rather than presenting the clear ovoid twin cerebellum + descending brainstem seen in `neural-brain-target.png`.
4. **Thin Single-Width `THREE.LineSegments` Without Tapered Hub Branching:** Uniform 1px GL lines lacking tapered variable stroke thickness, branching starburst junctions, and delicate secondary fill networks appeared sparse and synthetic under close inspection.

---

## 3. Selected Anatomical Modeling Approach & Licensing Verification (Gate R1)

### Comparative Evaluation of Approaches
1. **Approach 3 — Third-Party Anatomical Mesh:**
   - Researched standard academic/open repositories: **FreeSurfer (`fsaverage`)** carries MGH non-commercial restrictions (explicitly prohibited); **BodyParts3D (DBCLS)** is licensed under **CC-BY-SA 2.1 Japan** (not CC0), whose ShareAlike clause propagates copyleft obligations to derived meshes and assets rather than permitting unfettered clean commercial/sponsor deployment. Unverified third-party scans risk downstream license disputes. **Rejected.**
2. **Approach 2 — Expanded Pure Node.js Raw Buffer Generation:**
   - Generating 200k+ vertex multi-resolution smoothed meshes with boolean/laplacian-clean sulcal valleys purely inside inline JavaScript lacks native multi-res smoothing, subdivision surfaces, shrinkwrap/sculpt modifiers, and direct Cycles material/baking parity. **Rejected as sole mesh builder.**
3. **Approach 1 (Selected) — Clean-Room Original Blender 5.3.0 Multi-Part Anatomical Sculpt (`MIT / Original DATRONIX '27 Authorship`):**
   - Built deterministically in Blender 5.3.0 Python (`cinematic/build_anatomical_brain.py`, seed `27022027`) with **zero external anatomical scans or datasets**.
   - Generates five dedicated watertight anatomical sub-meshes (~180k–240k sculpted vertices total for Cycles, cleanly decimated/normal-baked later in Gate R3 for WebGL):
     - **Left & Right Cerebral Hemispheres:** Natural slight asymmetry, multi-level Subdivision Surface + anisotropic warped serpentine gyral & sharply incised sulcal field, explicit **Central Sulcus**, **Parieto-Occipital indentation**, deep overhang **Sylvian (Lateral) Fissure**, distinct frontal, parietal, temporal, and occipital lobes, plus corpus callosum / deep interhemispheric cleft.
     - **Left & Right Cerebellar Hemispheres + Vermis:** Ovoid anatomical lobes tucked underneath the occipital tentorial shelf with crisp, fine concentric horizontal folia grooves.
     - **Tapered Brainstem (Midbrain → Pons Bulge → Medulla Oblongata):** Anatomical ventral pons swelling and striated tapering brainstem descending anteriorly to the cerebellum at the target angle.
   - **Licensing Status:** 100% original authored code (`scripts/` / `cinematic/`), **MIT / DATRONIX '27 Original Authorship**, safe for public website deployment, paid registrations, sponsor branding, and offline Blender Cycles production.

---

## 4. Gate R1 Execution Targets
- Build high-resolution clean-room anatomical clay sculpture via `cinematic/build_anatomical_brain.py`.
- Render the 6 required Gate R1 clay verification captures under `reviews/reference-driven-brain/`:
  1. `01-r1-frontal-clay.png`
  2. `02-r1-lateral-clay.png`
  3. `03-r1-three-quarter-clay.png`
  4. `04-r1-rear-clay.png`
  5. `05-r1-cortical-folds-closeup.png`
  6. `06-r1-cerebellum-brainstem-closeup.png`
- Stop strictly after Gate R1 visual verification for project owner review before Gate R2 look-dev or Gate R3 integration.
