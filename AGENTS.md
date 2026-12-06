# DATRONIX '27 — Agent & Engineering Guidelines

## 1. Non-Negotiable Constraints
- **Truthfulness & Placeholders:** Never fabricate institutional achievements, office bearer names/positions, final event data, prices, payment QR codes, Google Form URLs, or credentials. Keep all unconfirmed records explicitly marked as placeholders.
- **Logo Integrity:** Use `/public/assets/branding/datronix-logo.png` and `/public/assets/branding/datronix-icon.png` without altering, stretching, or replacing them with text. If a standalone square D emblem is missing, use the explicitly marked temporary placeholder and report it.
- **Security First:** Never expose `SUPABASE_SERVICE_ROLE_KEY`, Google service credentials, or Resend API keys to client components. Never trust client-supplied prices, roles, eligibility, or payment verification flags.
- **Database Integrity:** Use normalized UUID relations, RLS policies, transactions, and atomic round publishing. Never implement the obsolete individual Trifecta model or flexible Trifecta rosters.
- **Office Bearers Carousel:** Never pause on hover. Always preserve equal centre-focus time for all 47 records and provide an explicit Pause/Play button.

## 2. Code Architecture Conventions
- Strict TypeScript (`strict: true`, no `any` escapes without justification).
- Server Components by default; `'use client'` only for interactive islands, 3D canvases, and motion wrappers.
- Centralize design tokens in `src/app/globals.css`, brand asset paths in `src/config/branding.ts`, and pending feature gates in `src/config/site.ts`.
- Keep GSAP for scroll/cinematic choreography and Framer Motion for UI micro-interactions—do not mix both on the same DOM node's transform properties.

## 3. Workflow Per Phase
1. Review `PROJECT_SPEC.md`, `BUSINESS_RULES.md`, and `DEVELOPMENT_ROADMAP.md`.
2. Implement phase deliverables incrementally.
3. Run `npm run typecheck`, `npm run lint`, and `npm run build`.
4. Verify visually and functionally in the browser.
5. Update `DEVELOPMENT_ROADMAP.md` and `DECISIONS.md`, then stop for project owner review when requested.
