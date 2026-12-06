# DATRONIX '27 — Business Rules

## 1. Confirmed Rules

### Symposium & Time Zone
- Symposium date is **February 12, 2027**.
- All schedules, countdowns, deadlines, and timestamps operate in **`Asia/Kolkata`**.
- Do not fabricate institutional statistics, achievements, or past editions.

### Accounts & Identifiers
- Every participant must hold an individual Datronix account with a unique Participant ID (e.g., `DTX-P-0001`).
- Every event registration uses an event-specific Team ID (e.g., `DTX-RR-0001`).
- Public IDs (`DTX-P-*`, `DTX-RR-*`, `DTX-TP-*`, `DTX-PAY-*`) are server-generated via database sequences and are **never** proof of payment or authentication credentials.
- Prevent duplicate membership for the same participant within the same event and enforce event min/max team sizes.

### Trifecta Team Pass (Authoritative Rules)
- Trifecta is strictly a **TEAM PASS** (never an individual pass).
- Supported team sizes: **3, 4, or 5 members**.
- Each team size has a separately configurable total price managed in the Super Admin portal. Prices are **not yet finalized** — display "Pricing To Be Announced" / "Coming Soon" until configured.
- The **team leader pays the full total amount** for the entire team.
- Preserved quoted pricing: changes to tier pricing must not alter already-submitted payment quotes.
- Each Trifecta team must select **exactly two eligible events**:
  1. Both events must support the pass's selected team size (`min_team_size <= team_size <= max_team_size`).
  2. Both events must be Trifecta-eligible (**Hack-O-Tank** and **Webify AI** are explicitly excluded).
  3. Both events must have capacity and open registration.
  4. Both events must have **non-overlapping schedules** in `Asia/Kolkata`.
- **Unified Roster:** Every member of the pass team MUST participate in BOTH selected events. Split teams and flexible event rosters are prohibited.
- **Generated IDs:** Each Trifecta team receives **1 master Pass ID** (`DTX-TP-XXXX`) and **2 separate event Team IDs** (`DTX-RR-XXXX`), generated at pass creation prior to payment verification.
- **Food Entitlement:** Every registered and confirmed pass member receives food entitlement.
- **Submission Gate:** Disable payment submission until the full team roster is formed, 2 compatible events are selected, all eligibility rules pass, and the tier price is configured.

### Hybrid Registration & Verification (Google Forms + Sheets)
- Exactly **two** master Google Forms exist:
  1. **Regular Event Registration** (individual participant submits own payment).
  2. **Trifecta Team Pass Registration** (only the team leader submits 1 payment reference and 1 proof for the entire team).
- Prefilled Google Form parameters are untrusted convenience hints only; server-side sync must validate against authoritative Supabase records.
- Payment screenshots alone never confirm payment.
- Synchronization from Google Sheets to Supabase must run server-side, verify expected amounts, detect duplicate UPI transaction references, validate eligibility, and remain idempotent with full audit logs.
- Regular team participation confirms only when all required members have verified payment coverage and valid team membership.
- Trifecta confirmation requires full verified payment and satisfied eligibility on both selected events.
- Only confirmed participants may access official competition results.

### Transactional Emails
- Confirmation emails are sent only after payment verification and participation confirmation via an idempotent `email_outbox` with retries.
- Email failures must never roll back valid participation confirmation.

### Command Centre & Scoring
- **Private Scoreboard Only:** Never expose other teams' scores, private rankings, draft scores, or personal info.
- A Trifecta Pass ID authorizes access only to the two associated event scoreboards for that team.
- Draft scores remain strictly invisible to participants until an authorized coordinator completes review, approves/overrides hybrid qualification recommendations (with mandatory audit reason on overrides), and executes **atomic round publication**.

## 2. Pending Policies (Configurable — Do Not Hardcode)
- Final authentication method (e.g., Google OAuth, Magic Link, Email+Password).
- Team joining approval policy (auto-join via Team ID vs. leader approval).
- Mixed registration policy (rules when a participant joins regular events alongside/outside Trifecta).
- Final Trifecta prices for 3, 4, and 5 members.
- Official event list, fees, team sizes, schedules, venues, and coordinator contacts.
