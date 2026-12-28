-- ProofA11y Initial Schema: PostgreSQL 18 + pgvector >= 0.8.7
-- Includes relational constraints, HNSW + GIN hybrid search indexes,
-- semantic violation fingerprinting, human approval state machine, and RLS tenant isolation.

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;
CREATE EXTENSION IF NOT EXISTS vector; -- Strictly pgvector >= 0.8.7 (patches CVE-2026-3172)

-- 1. Identity, Multi-Tenancy & RBAC
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email CITEXT UNIQUE NOT NULL,
    password_hash TEXT, -- Argon2id; NULL for OAuth-only accounts
    full_name TEXT NOT NULL,
    email_verified_at TIMESTAMPTZ,
    is_superadmin BOOLEAN NOT NULL DEFAULT FALSE,
    status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','SUSPENDED','DELETED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    plan_tier TEXT NOT NULL DEFAULT 'FREE' CHECK (plan_tier IN ('FREE','STARTER','GROWTH','AGENCY')),
    monthly_page_quota INT NOT NULL DEFAULT 1,
    monthly_token_budget_usd NUMERIC(10,4) NOT NULL DEFAULT 0.5000,
    branding_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE organization_members (
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('OWNER','ADMIN','EDITOR','VIEWER')),
    PRIMARY KEY (org_id, user_id)
);

-- 2. Sites, Scans, Violations & Semantic Fingerprints
CREATE TABLE sites (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    base_url TEXT NOT NULL,
    cms_stack TEXT NOT NULL DEFAULT 'UNKNOWN',
    github_repo_full_name TEXT,
    github_installation_id BIGINT,
    scan_schedule TEXT NOT NULL DEFAULT 'MANUAL' CHECK (scan_schedule IN ('MANUAL','WEEKLY','DAILY')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (org_id, base_url)
);

CREATE TABLE scans (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    site_id UUID NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
    target_url TEXT NOT NULL,
    wcag_target TEXT NOT NULL DEFAULT 'WCAG22AA',
    status TEXT NOT NULL CHECK (status IN ('QUEUED','AUDITING','REPAIRING','VERIFYING','COMPLETED','FAILED','CANCELLED')),
    detected_overlays JSONB NOT NULL DEFAULT '[]'::jsonb,
    before_violation_count INT NOT NULL DEFAULT 0,
    after_violation_count INT,
    before_screenshot_key TEXT,
    after_screenshot_key TEXT,
    duration_ms INT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ
);

CREATE TABLE violations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    scan_id UUID NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    source_layer TEXT NOT NULL CHECK (source_layer IN ('AXE_CORE','KEYBOARD_FOCUS','REFLOW_MOBILE','SEMANTIC_A11Y_TREE','OVERLAY_RISK')),
    wcag_sc TEXT NOT NULL,
    rule_id TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('CRITICAL','SERIOUS','MODERATE','MINOR')),
    semantic_fingerprint TEXT NOT NULL,
    css_selector TEXT NOT NULL,
    dom_snippet TEXT NOT NULL,
    computed_styles JSONB NOT NULL DEFAULT '{}'::jsonb,
    repair_route TEXT NOT NULL CHECK (repair_route IN ('DETERMINISTIC','LLM_TIER1','LLM_TIER2','MANUAL_GUIDED')),
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','PATCHED_VERIFIED','NEEDS_HUMAN_REVIEW','IGNORED'))
);

-- 3. Verified Patches, Shadow Runs & Human Approval State Machine
CREATE TABLE patches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    violation_id UUID NOT NULL REFERENCES violations(id) ON DELETE CASCADE,
    patch_format TEXT NOT NULL CHECK (patch_format IN ('CSS_TOKEN','HTML_DIFF','JSX_DIFF','SHOPIFY_LIQUID','OVERLAY_REMOVAL')),
    unified_diff TEXT NOT NULL,
    rationale TEXT NOT NULL,
    oklch_metadata JSONB,
    confidence NUMERIC(4,3) NOT NULL CHECK (confidence BETWEEN 0 AND 1),
    verification_status TEXT NOT NULL DEFAULT 'PENDING' CHECK (verification_status IN ('PENDING','VERIFIED_PASS','REJECTED_REGRESSION','NEEDS_HUMAN_REVIEW')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE verification_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patch_id UUID NOT NULL REFERENCES patches(id) ON DELETE CASCADE,
    attempt_no INT NOT NULL CHECK (attempt_no BETWEEN 1 AND 3),
    target_resolved BOOLEAN NOT NULL,
    new_violations_count INT NOT NULL,
    cls_delta NUMERIC(6,4) NOT NULL DEFAULT 0,
    accepted BOOLEAN NOT NULL,
    telemetry_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE approval_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    scan_id UUID NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    action_type TEXT NOT NULL CHECK (action_type IN ('OPEN_GITHUB_PR','PUBLISH_STATEMENT','APPLY_WEBHOOK')),
    payload_json JSONB NOT NULL,
    state TEXT NOT NULL DEFAULT 'PENDING_APPROVAL' CHECK (state IN ('PENDING_APPROVAL','APPROVED','REJECTED','EXECUTING','COMPLETED','FAILED','CANCELLED')),
    decided_by UUID REFERENCES users(id),
    decided_at TIMESTAMPTZ,
    external_ref TEXT,
    idempotency_key TEXT UNIQUE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 4. Agent Observability, Prompt Versioning, WCAG-RAG & Evidence Ledger
CREATE TABLE prompt_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    version TEXT NOT NULL,
    model_alias TEXT NOT NULL,
    template_text TEXT NOT NULL,
    input_schema JSONB NOT NULL,
    output_schema JSONB NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (name, version)
);

CREATE TABLE agent_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    scan_id UUID NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    status TEXT NOT NULL,
    steps_executed INT NOT NULL DEFAULT 0,
    total_input_tokens INT NOT NULL DEFAULT 0,
    total_output_tokens INT NOT NULL DEFAULT 0,
    estimated_cost_usd NUMERIC(10,6) NOT NULL DEFAULT 0,
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at TIMESTAMPTZ
);

CREATE TABLE knowledge_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID, -- NULL = public W3C WCAG 2.2 / APG corpus; non-NULL = tenant-isolated docs
    source_uri TEXT NOT NULL,
    wcag_sc TEXT,
    content TEXT NOT NULL,
    fts_tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
    embedding vector(1536) NOT NULL
);

CREATE TABLE evidence_bundles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    scan_id UUID UNIQUE NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    pdf_object_key TEXT NOT NULL,
    earl_jsonld_key TEXT NOT NULL,
    bundle_sha256 TEXT NOT NULL,
    automated_coverage_note TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE audit_logs (
    id BIGSERIAL PRIMARY KEY,
    org_id UUID NOT NULL,
    actor_user_id UUID,
    event_type TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Indexes (Performance + Hybrid Vector/Keyword RAG)
CREATE INDEX idx_scans_org_created ON scans (org_id, created_at DESC);
CREATE INDEX idx_violations_scan_fp ON violations (scan_id, semantic_fingerprint);
CREATE INDEX idx_kb_embedding_hnsw ON knowledge_chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX idx_kb_fts_gin ON knowledge_chunks USING gin (fts_tsv);

-- Tenant Isolation via Row-Level Security (RLS)
ALTER TABLE sites ENABLE ROW LEVEL SECURITY;
ALTER TABLE scans ENABLE ROW LEVEL SECURITY;
ALTER TABLE violations ENABLE ROW LEVEL SECURITY;
ALTER TABLE patches ENABLE ROW LEVEL SECURITY;
ALTER TABLE approval_requests ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation_sites ON sites
    USING (org_id = current_setting('app.current_org_id', true)::uuid);
CREATE POLICY tenant_isolation_scans ON scans
    USING (org_id = current_setting('app.current_org_id', true)::uuid);
CREATE POLICY tenant_isolation_violations ON violations
    USING (org_id = current_setting('app.current_org_id', true)::uuid);
CREATE POLICY tenant_isolation_patches ON patches
    USING (org_id = current_setting('app.current_org_id', true)::uuid);
CREATE POLICY tenant_isolation_approvals ON approval_requests
    USING (org_id = current_setting('app.current_org_id', true)::uuid);
