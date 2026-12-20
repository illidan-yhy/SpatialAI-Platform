-- Wallet and billing schema for PostgreSQL.
-- Exchange rule: CNY 1.00 (100 cents) = 10 points.
-- Current spatial omics task price: 3000 points.

BEGIN;

CREATE TABLE IF NOT EXISTS wallets (
    id BIGSERIAL PRIMARY KEY,
    wallet_id VARCHAR(80) NOT NULL UNIQUE,
    user_id BIGINT NOT NULL UNIQUE REFERENCES users(id),
    available_points BIGINT NOT NULL DEFAULT 0,
    frozen_points BIGINT NOT NULL DEFAULT 0,
    total_recharged_points BIGINT NOT NULL DEFAULT 0,
    total_bonus_points BIGINT NOT NULL DEFAULT 0,
    total_consumed_points BIGINT NOT NULL DEFAULT 0,
    version INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_wallet_available_points_nonnegative
        CHECK (available_points >= 0),
    CONSTRAINT ck_wallet_frozen_points_nonnegative
        CHECK (frozen_points >= 0),
    CONSTRAINT ck_wallet_totals_nonnegative
        CHECK (
            total_recharged_points >= 0
            AND total_bonus_points >= 0
            AND total_consumed_points >= 0
        )
);

CREATE INDEX IF NOT EXISTS idx_wallets_user_id
ON wallets(user_id);


CREATE TABLE IF NOT EXISTS pricing_rules (
    id BIGSERIAL PRIMARY KEY,
    pricing_rule_id VARCHAR(80) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    task_type VARCHAR(50) NOT NULL,
    pipeline_name VARCHAR(100) NOT NULL,
    model_name VARCHAR(100),
    points_required BIGINT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    effective_from TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    effective_to TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_pricing_points_positive CHECK (points_required > 0),
    CONSTRAINT ck_pricing_version_positive CHECK (version > 0),
    CONSTRAINT ck_pricing_effective_period CHECK (
        effective_to IS NULL OR effective_to > effective_from
    ),
    CONSTRAINT uq_pricing_rule_version UNIQUE (
        task_type,
        pipeline_name,
        version
    )
);

CREATE INDEX IF NOT EXISTS idx_pricing_rules_lookup
ON pricing_rules(task_type, pipeline_name, is_active);


CREATE TABLE IF NOT EXISTS recharge_packages (
    id BIGSERIAL PRIMARY KEY,
    package_id VARCHAR(80) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    amount_cents BIGINT NOT NULL,
    base_points BIGINT NOT NULL,
    bonus_points BIGINT NOT NULL DEFAULT 0,
    currency VARCHAR(3) NOT NULL DEFAULT 'CNY',
    display_order INTEGER NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_recharge_amount_positive CHECK (amount_cents > 0),
    CONSTRAINT ck_recharge_base_points_positive CHECK (base_points > 0),
    CONSTRAINT ck_recharge_bonus_points_nonnegative CHECK (bonus_points >= 0),
    -- 1 yuan = 10 points: 100 cents = 10 base points.
    CONSTRAINT ck_recharge_exchange_rate CHECK (
        amount_cents = base_points * 10
    ),
    CONSTRAINT ck_recharge_currency CHECK (currency = 'CNY')
);

CREATE INDEX IF NOT EXISTS idx_recharge_packages_active_order
ON recharge_packages(is_active, display_order);


CREATE TABLE IF NOT EXISTS payment_orders (
    id BIGSERIAL PRIMARY KEY,
    order_no VARCHAR(80) NOT NULL UNIQUE,
    user_id BIGINT NOT NULL REFERENCES users(id),
    wallet_id BIGINT NOT NULL REFERENCES wallets(id),
    package_id BIGINT REFERENCES recharge_packages(id),
    provider VARCHAR(30) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'pending',
    amount_cents BIGINT NOT NULL,
    base_points BIGINT NOT NULL,
    bonus_points BIGINT NOT NULL DEFAULT 0,
    currency VARCHAR(3) NOT NULL DEFAULT 'CNY',
    provider_transaction_id VARCHAR(128) UNIQUE,
    code_url TEXT,
    expires_at TIMESTAMP,
    paid_at TIMESTAMP,
    closed_at TIMESTAMP,
    refunded_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_payment_provider CHECK (
        provider IN ('manual', 'wechat', 'alipay')
    ),
    CONSTRAINT ck_payment_status CHECK (
        status IN (
            'pending',
            'paid',
            'closed',
            'failed',
            'refunding',
            'refunded'
        )
    ),
    CONSTRAINT ck_payment_amount_positive CHECK (amount_cents > 0),
    CONSTRAINT ck_payment_base_points_positive CHECK (base_points > 0),
    CONSTRAINT ck_payment_bonus_points_nonnegative CHECK (bonus_points >= 0),
    CONSTRAINT ck_payment_exchange_rate CHECK (
        amount_cents = base_points * 10
    ),
    CONSTRAINT ck_payment_currency CHECK (currency = 'CNY')
);

CREATE INDEX IF NOT EXISTS idx_payment_orders_user_created
ON payment_orders(user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_payment_orders_status_created
ON payment_orders(status, created_at);


CREATE TABLE IF NOT EXISTS wallet_transactions (
    id BIGSERIAL PRIMARY KEY,
    transaction_id VARCHAR(80) NOT NULL UNIQUE,
    wallet_id BIGINT NOT NULL REFERENCES wallets(id),
    user_id BIGINT NOT NULL REFERENCES users(id),
    transaction_type VARCHAR(30) NOT NULL,
    available_delta BIGINT NOT NULL DEFAULT 0,
    frozen_delta BIGINT NOT NULL DEFAULT 0,
    available_after BIGINT NOT NULL,
    frozen_after BIGINT NOT NULL,
    upload_id BIGINT REFERENCES uploads(id),
    task_id BIGINT REFERENCES tasks(id),
    payment_order_id BIGINT REFERENCES payment_orders(id),
    operator_user_id BIGINT REFERENCES users(id),
    idempotency_key VARCHAR(160) NOT NULL UNIQUE,
    description TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_wallet_transaction_type CHECK (
        transaction_type IN (
            'recharge',
            'bonus',
            'reserve',
            'consume',
            'release',
            'refund',
            'admin_grant',
            'admin_deduct',
            'expire'
        )
    ),
    CONSTRAINT ck_wallet_transaction_has_change CHECK (
        available_delta <> 0 OR frozen_delta <> 0
    ),
    CONSTRAINT ck_wallet_transaction_balances_nonnegative CHECK (
        available_after >= 0 AND frozen_after >= 0
    )
);

CREATE INDEX IF NOT EXISTS idx_wallet_transactions_wallet_created
ON wallet_transactions(wallet_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_wallet_transactions_user_created
ON wallet_transactions(user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_wallet_transactions_task
ON wallet_transactions(task_id);

CREATE INDEX IF NOT EXISTS idx_wallet_transactions_upload
ON wallet_transactions(upload_id);

CREATE INDEX IF NOT EXISTS idx_wallet_transactions_payment_order
ON wallet_transactions(payment_order_id);


-- Created together with the upload session. Points remain frozen while the
-- image is uploading and while its task is queued/running. task_id is filled
-- only when the user submits the analysis task for this upload.
CREATE TABLE IF NOT EXISTS analysis_billings (
    id BIGSERIAL PRIMARY KEY,
    billing_id VARCHAR(80) NOT NULL UNIQUE,
    upload_id BIGINT NOT NULL UNIQUE REFERENCES uploads(id),
    task_id BIGINT UNIQUE REFERENCES tasks(id),
    user_id BIGINT NOT NULL REFERENCES users(id),
    wallet_id BIGINT NOT NULL REFERENCES wallets(id),
    pricing_rule_id BIGINT REFERENCES pricing_rules(id),
    pricing_version INTEGER NOT NULL,
    points_required BIGINT NOT NULL,
    billing_status VARCHAR(30) NOT NULL DEFAULT 'reserved',
    reserve_transaction_id BIGINT UNIQUE REFERENCES wallet_transactions(id),
    consume_transaction_id BIGINT UNIQUE REFERENCES wallet_transactions(id),
    refund_transaction_id BIGINT UNIQUE REFERENCES wallet_transactions(id),
    refund_reason TEXT,
    expires_at TIMESTAMP NOT NULL,
    task_attached_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    settled_at TIMESTAMP,
    refunded_at TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_analysis_billing_points_positive CHECK (points_required > 0),
    CONSTRAINT ck_analysis_billing_pricing_version_positive CHECK (
        pricing_version > 0
    ),
    CONSTRAINT ck_analysis_billing_status CHECK (
        billing_status IN ('reserved', 'charged', 'refunded', 'waived')
    )
);

CREATE INDEX IF NOT EXISTS idx_analysis_billings_user_created
ON analysis_billings(user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_analysis_billings_status_expiry
ON analysis_billings(billing_status, expires_at);


-- Create empty wallets for existing users. New users should receive a wallet
-- in the same transaction that creates the user.
INSERT INTO wallets (wallet_id, user_id)
SELECT 'wal_' || md5(random()::text || clock_timestamp()::text || id::text), id
FROM users
ON CONFLICT (user_id) DO NOTHING;


-- Current price: one spatial omics task costs 3000 points.
INSERT INTO pricing_rules (
    pricing_rule_id,
    name,
    task_type,
    pipeline_name,
    points_required,
    version,
    is_active
)
VALUES (
    'price_spatial_omics_v1',
    '标准空间组学分析',
    'spatial_omics_pipeline',
    'as_virtual_transcriptomics',
    3000,
    1,
    TRUE
)
ON CONFLICT (task_type, pipeline_name, version) DO NOTHING;


-- Initial packages follow the fixed 1 yuan = 10 points exchange rule.
INSERT INTO recharge_packages (
    package_id,
    name,
    amount_cents,
    base_points,
    bonus_points,
    display_order
)
VALUES
    ('pkg_cny_100', '100元充值包', 10000, 1000, 0, 10),
    ('pkg_cny_300', '单次分析充值包', 30000, 3000, 0, 20),
    ('pkg_cny_1000', '1000元充值包', 100000, 10000, 0, 30)
ON CONFLICT (package_id) DO NOTHING;

COMMIT;
