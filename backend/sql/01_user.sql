CREATE TABLE users
(
    id BIGSERIAL PRIMARY KEY,

    -- 登录信息
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,

    -- 用户信息
    nickname VARCHAR(100),
    email VARCHAR(255) UNIQUE,
    avatar VARCHAR(500),

    -- 用户状态
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_admin BOOLEAN NOT NULL DEFAULT FALSE,

    -- 时间信息
    last_login TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_username
ON users(username);


CREATE INDEX idx_users_email
ON users(email);


CREATE INDEX idx_users_is_active
ON users(is_active);