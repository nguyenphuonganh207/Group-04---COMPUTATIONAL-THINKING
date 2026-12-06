-- ============================================================================
-- Smart Receipt Database Schema Migration (Supabase / PostgreSQL)
-- Idempotent migration: updates existing `public.users` and creates all 7
-- dependent ERD tables with foreign keys, constraints, and indexes.
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 1. Core: `users` (already exists on Supabase -> add `google_sub` safely)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.users (
    id              UUID PRIMARY KEY,
    email           VARCHAR(255) NOT NULL,
    name            VARCHAR(120) NOT NULL,
    auth_provider   VARCHAR(16) NOT NULL DEFAULT 'local',
    google_sub      VARCHAR(128),
    password_hash   VARCHAR(255),
    avatar_url      TEXT,
    email_verified  BOOLEAN NOT NULL DEFAULT FALSE,
    is_demo         BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_users_auth_provider CHECK (auth_provider IN ('local', 'google', 'both'))
);

ALTER TABLE public.users
    ADD COLUMN IF NOT EXISTS google_sub VARCHAR(128);

-- Backfill google_sub from legacy firebase_uid if that column still exists
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'users'
          AND column_name = 'firebase_uid'
    ) THEN
        EXECUTE '
            UPDATE public.users
            SET google_sub = firebase_uid
            WHERE google_sub IS NULL AND firebase_uid IS NOT NULL
        ';
    END IF;
END $$;

CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email ON public.users (email);
CREATE UNIQUE INDEX IF NOT EXISTS ix_users_google_sub ON public.users (google_sub);

-- ----------------------------------------------------------------------------
-- 2. Core: `budgets` (users 1 --- 0..* budgets)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.budgets (
    id              UUID PRIMARY KEY,
    user_id         UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    category_code   VARCHAR(32) NOT NULL,
    limit_cents     INTEGER NOT NULL DEFAULT 0,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_budgets_user_category UNIQUE (user_id, category_code),
    CONSTRAINT ck_budgets_limit_non_negative CHECK (limit_cents >= 0)
);

CREATE INDEX IF NOT EXISTS ix_budgets_user_id ON public.budgets (user_id);

-- ----------------------------------------------------------------------------
-- 3. Self-Learning: `learned_rules` (users 1 --- 0..* learned_rules)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.learned_rules (
    id              UUID PRIMARY KEY,
    user_id         UUID REFERENCES public.users(id) ON DELETE CASCADE,
    scope           VARCHAR(16) NOT NULL DEFAULT 'user',
    rule_type       VARCHAR(32) NOT NULL,
    pattern_key     VARCHAR(255) NOT NULL,
    target_value    VARCHAR(64) NOT NULL,
    spatial_hint    JSONB,
    support_count   INTEGER NOT NULL DEFAULT 1,
    confidence      DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_learned_rules_scope CHECK (scope IN ('user', 'global')),
    CONSTRAINT ck_learned_rules_confidence_range CHECK (confidence >= 0.0 AND confidence <= 1.0),
    CONSTRAINT ck_learned_rules_support_non_negative CHECK (support_count >= 0)
);

CREATE INDEX IF NOT EXISTS ix_learned_rules_user_id ON public.learned_rules (user_id);
CREATE INDEX IF NOT EXISTS ix_learned_rules_scope ON public.learned_rules (scope);
CREATE INDEX IF NOT EXISTS ix_learned_rules_rule_type ON public.learned_rules (rule_type);
CREATE INDEX IF NOT EXISTS ix_learned_rules_pattern_key ON public.learned_rules (pattern_key);

-- ----------------------------------------------------------------------------
-- 4. Pipeline & Extraction: `receipts` (users 1 --- 0..* receipts)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.receipts (
    id                      UUID PRIMARY KEY,
    user_id                 UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    external_ref            VARCHAR(128),
    store                   VARCHAR(255),
    receipt_date            DATE,
    date_raw                VARCHAR(64),
    date_ambiguous          BOOLEAN NOT NULL DEFAULT FALSE,
    currency                VARCHAR(8) NOT NULL DEFAULT 'MYR',
    primary_category        VARCHAR(16),
    subtotal_cents          INTEGER,
    tax_cents               INTEGER NOT NULL DEFAULT 0,
    discount_cents          INTEGER NOT NULL DEFAULT 0,
    rounding_cents          INTEGER NOT NULL DEFAULT 0,
    extracted_total_cents   INTEGER,
    calculated_total_cents  INTEGER NOT NULL DEFAULT 0,
    total_candidates        JSONB NOT NULL DEFAULT '[]'::jsonb,
    guardrail_is_receipt    BOOLEAN NOT NULL DEFAULT TRUE,
    guardrail_score         INTEGER NOT NULL DEFAULT 0,
    guardrail_reasons       JSONB NOT NULL DEFAULT '[]'::jsonb,
    validation_status       VARCHAR(20) NOT NULL DEFAULT 'NEEDS_REVIEW',
    save_mode               VARCHAR(20) NOT NULL DEFAULT 'auto',
    is_user_edited          BOOLEAN NOT NULL DEFAULT FALSE,
    edit_count              INTEGER NOT NULL DEFAULT 0,
    warnings                JSONB NOT NULL DEFAULT '[]'::jsonb,
    pipeline_version        VARCHAR(32),
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_receipts_validation_status CHECK (validation_status IN ('OK', 'NEEDS_REVIEW', 'REJECTED')),
    CONSTRAINT ck_receipts_guardrail_score CHECK (guardrail_score >= 0 AND guardrail_score <= 8),
    CONSTRAINT ck_receipts_edit_count_non_negative CHECK (edit_count >= 0)
);

CREATE INDEX IF NOT EXISTS ix_receipts_user_id ON public.receipts (user_id);
CREATE INDEX IF NOT EXISTS ix_receipts_external_ref ON public.receipts (external_ref);
CREATE INDEX IF NOT EXISTS ix_receipts_receipt_date ON public.receipts (receipt_date);
CREATE INDEX IF NOT EXISTS ix_receipts_primary_category ON public.receipts (primary_category);
CREATE INDEX IF NOT EXISTS ix_receipts_validation_status ON public.receipts (validation_status);

-- ----------------------------------------------------------------------------
-- 5. Pipeline & Extraction: `receipt_payloads` (receipts 1 --- 0..1 receipt_payloads)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.receipt_payloads (
    receipt_id      UUID PRIMARY KEY REFERENCES public.receipts(id) ON DELETE CASCADE,
    raw_text        TEXT,
    semantic_lines  JSONB,
    ocr_boxes       JSONB,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- 6. OCR-Extraction & Items: `receipt_items` (receipts 1 --- 0..* receipt_items)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.receipt_items (
    id                  UUID PRIMARY KEY,
    receipt_id          UUID NOT NULL REFERENCES public.receipts(id) ON DELETE CASCADE,
    item_index          INTEGER NOT NULL,
    name                VARCHAR(255) NOT NULL,
    normalized_name     VARCHAR(255),
    quantity            DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    unit_price_cents    INTEGER NOT NULL DEFAULT 0,
    line_total_cents    INTEGER NOT NULL DEFAULT 0,
    predicted_category  VARCHAR(16),
    manual_category     VARCHAR(16),
    final_category      VARCHAR(16) NOT NULL DEFAULT 'Other',
    confidence          DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    method              VARCHAR(32),
    was_edited          BOOLEAN NOT NULL DEFAULT FALSE,
    source_box_ids      JSONB,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_receipt_items_receipt_index UNIQUE (receipt_id, item_index),
    CONSTRAINT ck_receipt_items_confidence_range CHECK (confidence >= 0.0 AND confidence <= 1.0),
    CONSTRAINT ck_receipt_items_index_non_negative CHECK (item_index >= 0)
);

CREATE INDEX IF NOT EXISTS ix_receipt_items_receipt_id ON public.receipt_items (receipt_id);
CREATE INDEX IF NOT EXISTS ix_receipt_items_final_category ON public.receipt_items (final_category);

-- ----------------------------------------------------------------------------
-- 7. Feedback & Self-Learning: `ground_truth_snapshots`
--    (receipts 1 --- 0..* ground_truth_snapshots, users 1 --- 0..* ground_truth_snapshots)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.ground_truth_snapshots (
    id                  UUID PRIMARY KEY,
    receipt_id          UUID NOT NULL REFERENCES public.receipts(id) ON DELETE CASCADE,
    user_id             UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    trigger_event       VARCHAR(32) NOT NULL,
    extracted_snapshot  JSONB NOT NULL,
    corrected_snapshot  JSONB NOT NULL,
    edited_fields       JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_ground_truth_snapshots_receipt_id ON public.ground_truth_snapshots (receipt_id);
CREATE INDEX IF NOT EXISTS ix_ground_truth_snapshots_user_id ON public.ground_truth_snapshots (user_id);

-- ----------------------------------------------------------------------------
-- 8. Feedback & Self-Learning: `correction_logs`
--    (receipts 1 --- 0..* correction_logs, ground_truth_snapshots 1 --- 0..* correction_logs)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.correction_logs (
    id                      UUID PRIMARY KEY,
    receipt_id              UUID NOT NULL REFERENCES public.receipts(id) ON DELETE CASCADE,
    gt_snapshot_id          UUID REFERENCES public.ground_truth_snapshots(id) ON DELETE SET NULL,
    target_type             VARCHAR(32) NOT NULL,
    item_index              INTEGER,
    box_index               INTEGER,
    field_name              VARCHAR(64) NOT NULL,
    old_value               TEXT,
    new_value               TEXT,
    from_confidence         DOUBLE PRECISION,
    triggered_rule_update   BOOLEAN NOT NULL DEFAULT FALSE,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_correction_logs_from_confidence_range CHECK (
        from_confidence IS NULL OR (from_confidence >= 0.0 AND from_confidence <= 1.0)
    )
);

CREATE INDEX IF NOT EXISTS ix_correction_logs_receipt_id ON public.correction_logs (receipt_id);
CREATE INDEX IF NOT EXISTS ix_correction_logs_gt_snapshot_id ON public.correction_logs (gt_snapshot_id);

COMMIT;
