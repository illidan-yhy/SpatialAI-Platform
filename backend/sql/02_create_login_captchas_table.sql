CREATE TABLE IF NOT EXISTS login_captchas
(
    id BIGSERIAL PRIMARY KEY,
    captcha_id VARCHAR(64) NOT NULL UNIQUE,
    code_hash VARCHAR(64) NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    used_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_login_captchas_captcha_id
ON login_captchas(captcha_id);

CREATE INDEX IF NOT EXISTS idx_login_captchas_expires_at
ON login_captchas(expires_at);
