# DATRONIX '27

Official web platform for **DATRONIX '27**, the technical symposium hosted by the **Department of Artificial Intelligence and Data Science, Easwari Engineering College**, on **February 12, 2027** (`Asia/Kolkata`).

## Documentation Index
- [Project Specification](./PROJECT_SPEC.md)
- [Imperial Crimson Design System](./DESIGN_SYSTEM.md)
- [Database Schema Blueprint](./DATABASE_SCHEMA.md)
- [Business Rules](./BUSINESS_RULES.md)
- [Animation & 3D Specification](./ANIMATION_SPEC.md)
- [Agent & Engineering Guidelines](./AGENTS.md)
- [Development Roadmap](./DEVELOPMENT_ROADMAP.md)
- [Decisions & Pending Items](./DECISIONS.md)
- [Cinematic Pipeline & Scene Manifest](./cinematic/README.md)
- [Clean-Room Procedural Asset Provenance & Licenses](./cinematic/ASSET_LICENSES.md)

## Quick Start (Phase 1–2.2 Hybrid Neural Intelligence — Procedural `PEND-010` Resolved)
1. Copy `.env.example` to `.env.local` and fill in available configuration (leave registration/payment flags disabled until production setup).
2. Install dependencies:
   ```bash
   npm install
   ```
3. Run development server (or append `?debug=1` for WebGL FPS, P50/P95 frame ms, pixel-budget DPR, full-pass draw-call, and GPU renderer telemetry):
   ```bash
   npm run dev
   ```
4. Verify type checking, linting, and production build:
   ```bash
   npm run typecheck
   npm run lint
   npm run build
   ```
