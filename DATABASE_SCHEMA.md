# DATRONIX '27 — Database Schema Blueprint

All internal relationships use PostgreSQL `uuid` primary/foreign keys. Human-readable public identifiers (`DTX-P-0001`, `DTX-RR-0001`, `DTX-TP-0001`, `DTX-PAY-0001`) are generated transaction-safely via `public_id_sequences` on the server and are never used as authentication secrets.

## 1. Core Identity & RBAC
- `participants` — `id (uuid PK)`, `auth_user_id (uuid unique)`, `participant_code (text unique, e.g. DTX-P-0001)`, `full_name`, `email`, `phone`, `college`, `department`, `year_of_study`, `created_at`, `updated_at`.
- `user_roles` — `id (uuid PK)`, `auth_user_id (uuid)`, `role ('super_admin' | 'registration_team' | 'event_coordinator' | 'participant')`, `granted_by`, `created_at`.
- `coordinator_assignments` — `id (uuid PK)`, `auth_user_id (uuid)`, `event_id (uuid FK -> events)`, `created_at` (unique `(auth_user_id, event_id)`).

## 2. Events & Scheduling
- `events` — `id (uuid PK)`, `slug (unique)`, `title`, `category ('technical' | 'non_technical')`, `short_description`, `description`, `rules_markdown`, `poster_url`, `min_team_size (int CHECK >= 1)`, `max_team_size (int CHECK >= min_team_size)`, `fee_amount (numeric(10,2))`, `fee_basis ('per_person' | 'per_team')`, `capacity_teams (int)`, `trifecta_eligible (boolean)`, `is_registration_open (boolean)`, `coordinator_contact_info (jsonb)`, `prize_info (jsonb)`, `is_placeholder (boolean)`, `created_at`, `updated_at`.
- `event_schedules` — `id (uuid PK)`, `event_id (uuid FK -> events)`, `session_label`, `round_number (int)`, `venue`, `starts_at (timestamptz)`, `ends_at (timestamptz CHECK > starts_at)`, `status ('upcoming' | 'ongoing' | 'completed' | 'delayed')`.

## 3. Teams, Registrations & Trifecta Passes
- `teams` — `id (uuid PK)`, `team_code (text unique, e.g. DTX-RR-0001)`, `event_id (uuid FK -> events)`, `team_name`, `leader_participant_id (uuid FK -> participants)`, `registration_source ('regular' | 'trifecta')`, `trifecta_pass_id (uuid nullable FK -> trifecta_passes)`, `status ('forming' | 'pending_payment' | 'confirmed' | 'cancelled')`, `created_at`.
- `team_members` — `id (uuid PK)`, `team_id (uuid FK -> teams)`, `participant_id (uuid FK -> participants)`, `event_id (uuid FK -> events)`, `role ('leader' | 'member')`, `join_status ('pending' | 'approved' | 'removed')`, `joined_at`.
  - Unique constraints: `(team_id, participant_id)` and `(event_id, participant_id)` where `join_status = 'approved'` to prevent duplicate event membership.
- `event_registrations` — `id (uuid PK)`, `registration_ref (text unique)`, `team_id (uuid FK -> teams)`, `participant_id (uuid nullable FK -> participants)`, `event_id (uuid FK -> events)`, `expected_amount (numeric(10,2))`, `payment_status ('unpaid' | 'submitted' | 'verified' | 'rejected')`, `confirmation_status ('pending' | 'confirmed' | 'cancelled')`, `confirmed_at`.
- `pass_pricing_tiers` — `id (uuid PK)`, `team_size (int unique CHECK team_size IN (3,4,5))`, `total_price (numeric(10,2) nullable)`, `is_price_configured (boolean default false)`, `updated_by`, `updated_at`.
- `trifecta_passes` — `id (uuid PK)`, `pass_code (text unique, e.g. DTX-TP-0001)`, `leader_participant_id (uuid FK -> participants)`, `team_size (int CHECK team_size IN (3,4,5))`, `pricing_tier_id (uuid FK -> pass_pricing_tiers)`, `quoted_total_price (numeric(10,2))`, `status ('draft' | 'ready_for_payment' | 'submitted' | 'confirmed' | 'rejected')`, `created_at`, `confirmed_at`.
- `pass_members` — `id (uuid PK)`, `pass_id (uuid FK -> trifecta_passes)`, `participant_id (uuid FK -> participants)`, `role ('leader' | 'member')`, `joined_at`. Unique `(pass_id, participant_id)`.
- `pass_event_selections` — `id (uuid PK)`, `pass_id (uuid FK -> trifecta_passes)`, `event_id (uuid FK -> events)`, `team_id (uuid FK -> teams)`, `slot_index (int CHECK slot_index IN (1,2))`. Unique `(pass_id, slot_index)` and `(pass_id, event_id)`.
- `food_entitlements` — `id (uuid PK)`, `pass_id (uuid FK -> trifecta_passes)`, `participant_id (uuid FK -> participants)`, `is_eligible (boolean default false)`, `redeemed_at (timestamptz nullable)`, `redeemed_by (uuid nullable)`.

## 4. Payments, Google Forms & Sync Audit
- `payments` — `id (uuid PK)`, `payment_ref (text unique, e.g. DTX-PAY-0001)`, `registration_kind ('regular' | 'trifecta')`, `expected_amount (numeric(10,2))`, `submitted_amount (numeric(10,2))`, `verified_amount (numeric(10,2))`, `upi_transaction_ref (text unique nullable)`, `proof_storage_path (text nullable)`, `verification_status ('pending' | 'verified' | 'rejected' | 'flagged')`, `verification_remarks`, `verified_by`, `verified_at`.
- `payment_allocations` — `id (uuid PK)`, `payment_id (uuid FK -> payments)`, `event_registration_id (uuid nullable FK -> event_registrations)`, `trifecta_pass_id (uuid nullable FK -> trifecta_passes)`, `allocated_amount (numeric(10,2))`.
- `google_form_submissions` — `id (uuid PK)`, `form_type ('regular' | 'trifecta')`, `external_response_id (text unique)`, `raw_payload (jsonb)`, `submitted_at`.
- `sync_batches` — `id (uuid PK)`, `source ('google_sheets_api' | 'apps_script')`, `started_at`, `completed_at`, `status`, `records_processed`, `records_failed`, `error_summary (jsonb)`.
- `sync_batch_records` — `id (uuid PK)`, `batch_id (uuid FK -> sync_batches)`, `row_number (int)`, `idempotency_key (text unique)`, `registration_ref`, `status ('applied' | 'skipped' | 'error')`, `error_message`, `raw_row (jsonb)`.

## 5. Command Centre, Rounds & Scoring
- `event_rounds` — `id (uuid PK)`, `event_id (uuid FK -> events)`, `round_number (int)`, `title`, `status ('draft' | 'scoring' | 'published')`, `published_at`, `published_by`. Unique `(event_id, round_number)`.
- `scoring_criteria` — `id (uuid PK)`, `round_id (uuid FK -> event_rounds)`, `name`, `max_score (numeric(8,2))`, `weight (numeric(6,4))`, `sort_order (int)`.
- `round_entries` — `id (uuid PK)`, `round_id (uuid FK -> event_rounds)`, `team_id (uuid FK -> teams)`, `attendance_status ('registered' | 'present' | 'absent')`, `time_taken_ms (bigint nullable)`. Unique `(round_id, team_id)`.
- `draft_scores` — `id (uuid PK)`, `round_entry_id (uuid FK -> round_entries)`, `criterion_id (uuid FK -> scoring_criteria)`, `score (numeric(8,2))`, `entered_by (uuid)`, `updated_at`. (Strictly restricted via RLS to assigned coordinators & super admin.)
- `qualification_rules` — `id (uuid PK)`, `round_id (uuid unique FK -> event_rounds)`, `rule_type ('top_n' | 'min_score' | 'weighted' | 'time_based' | 'cumulative' | 'head_to_head')`, `config (jsonb)`, `tie_breaker_config (jsonb)`.
- `qualification_decisions` — `id (uuid PK)`, `round_entry_id (uuid unique FK -> round_entries)`, `recommended_status ('qualified' | 'eliminated' | 'waitlisted')`, `final_status ('qualified' | 'eliminated' | 'waitlisted')`, `is_overridden (boolean)`, `override_reason (text)`, `decided_by (uuid)`, `decided_at`.
- `published_results` — `id (uuid PK)`, `round_id (uuid FK -> event_rounds)`, `team_id (uuid FK -> teams)`, `total_score (numeric(10,2))`, `criteria_breakdown (jsonb)`, `qualification_status`, `next_round_note`, `published_at`. (Visible via RLS only to confirmed participants on the matching team or Trifecta pass.)

## 6. Communications, CMS & Operations
- `announcements` — `id (uuid PK)`, `event_id (uuid nullable FK -> events)`, `title`, `body`, `severity`, `is_published`, `created_by`, `created_at`.
- `notifications` — `id (uuid PK)`, `participant_id (uuid FK -> participants)`, `title`, `body`, `read_at`, `created_at`.
- `email_outbox` — `id (uuid PK)`, `idempotency_key (text unique)`, `recipient_email`, `template_key`, `payload (jsonb)`, `status ('pending' | 'sent' | 'failed')`, `attempts (int)`, `last_error`, `sent_at`, `created_at`.
- `office_bearers` — `id (uuid PK)`, `display_order (int unique)`, `full_name`, `position`, `photo_url`, `is_placeholder (boolean)`, `is_active (boolean)`.
- `sponsors` — `id (uuid PK)`, `name`, `tier`, `logo_url`, `website_url`, `display_order`, `is_placeholder (boolean)`, `is_active (boolean)`.
- `audit_logs` — `id (uuid PK)`, `actor_id (uuid nullable)`, `actor_role`, `action`, `entity_type`, `entity_id`, `metadata (jsonb)`, `created_at`.
- `website_settings` — `key (text PK)`, `value (jsonb)`, `updated_by`, `updated_at`.
- `public_id_sequences` — `prefix (text PK)`, `last_value (bigint not null default 0)`.
