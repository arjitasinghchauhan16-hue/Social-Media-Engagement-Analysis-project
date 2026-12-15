-- ============================================================================
-- 01_ddl_star_schema.sql
-- Target RDBMS: Oracle Database 19c / 21c
-- Star schema for Sports & Entertainment Social Media Engagement Analysis
-- ============================================================================

-- Clean re-run drop block
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE fact_post_engagement CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE dim_creator CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE dim_content_type CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE dim_date CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE dim_time_slot CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE stg_social_posts CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

-- Staging table mirroring cleaned flat CSV export before star-schema load
CREATE TABLE stg_social_posts (
    post_id             VARCHAR2(15)   NOT NULL,
    creator_id          VARCHAR2(10)   NOT NULL,
    creator_name        VARCHAR2(80)   NOT NULL,
    category            VARCHAR2(60)   NOT NULL,
    platform            VARCHAR2(25)   NOT NULL,
    content_type        VARCHAR2(60)   NOT NULL,
    title               VARCHAR2(250),
    hashtags            VARCHAR2(250),
    published_at_iso    VARCHAR2(25)   NOT NULL,
    post_date           VARCHAR2(10)   NOT NULL,
    post_year           NUMBER(4)      NOT NULL,
    post_quarter        VARCHAR2(2)    NOT NULL,
    post_month_num      NUMBER(2)      NOT NULL,
    post_month_name     VARCHAR2(12)   NOT NULL,
    day_of_week_num     NUMBER(1)      NOT NULL,
    day_name            VARCHAR2(15)   NOT NULL,
    post_hour           NUMBER(2)      NOT NULL,
    day_part            VARCHAR2(25)   NOT NULL,
    is_weekend          NUMBER(1)      NOT NULL,
    duration_sec        NUMBER(6),
    views               NUMBER(12),
    likes               NUMBER(12),
    comments            NUMBER(12),
    shares              NUMBER(12),
    saves               NUMBER(12),
    total_interactions  NUMBER(12),
    engagement_rate_pct NUMBER(10, 4),
    post_status         VARCHAR2(20)   NOT NULL,
    is_deleted          NUMBER(1)      NOT NULL,
    is_zero_view        NUMBER(1)      NOT NULL,
    is_corrupted        NUMBER(1)      NOT NULL,
    is_viral_outlier    NUMBER(1)      NOT NULL,
    country             VARCHAR2(40),
    follower_count      NUMBER(12)
);

-- Dimension: Creators / Channels
CREATE TABLE dim_creator (
    creator_id      VARCHAR2(10)   PRIMARY KEY,
    creator_name    VARCHAR2(80)   NOT NULL,
    category        VARCHAR2(60)   NOT NULL,
    country         VARCHAR2(40)   NOT NULL,
    follower_count  NUMBER(12)     NOT NULL CHECK (follower_count >= 0),
    follower_tier   VARCHAR2(35)   NOT NULL
);

-- Dimension: Content Types
CREATE TABLE dim_content_type (
    content_type_id    VARCHAR2(10)  PRIMARY KEY,
    content_type_name  VARCHAR2(60)  NOT NULL UNIQUE,
    format_group       VARCHAR2(35)  NOT NULL
);

-- Dimension: Calendar Date
CREATE TABLE dim_date (
    date_key         NUMBER(8)     PRIMARY KEY,
    post_date        DATE          NOT NULL UNIQUE,
    post_year        NUMBER(4)     NOT NULL,
    post_quarter     VARCHAR2(2)   NOT NULL,
    post_month_num   NUMBER(2)     NOT NULL CHECK (post_month_num BETWEEN 1 AND 12),
    post_month_name  VARCHAR2(12)  NOT NULL,
    day_of_week_num  NUMBER(1)     NOT NULL CHECK (day_of_week_num BETWEEN 1 AND 7),
    day_name         VARCHAR2(15)  NOT NULL,
    is_weekend       NUMBER(1)     NOT NULL CHECK (is_weekend IN (0, 1))
);

-- Dimension: Hourly Time Slots
CREATE TABLE dim_time_slot (
    hour_key          NUMBER(2)     PRIMARY KEY CHECK (hour_key BETWEEN 0 AND 23),
    hour_label        VARCHAR2(5)   NOT NULL,
    day_part          VARCHAR2(25)  NOT NULL,
    is_prime_evening  NUMBER(1)     NOT NULL CHECK (is_prime_evening IN (0, 1))
);

-- Fact Table: Post-Level Engagement Metrics
CREATE TABLE fact_post_engagement (
    post_id              VARCHAR2(15)   PRIMARY KEY,
    creator_id           VARCHAR2(10)   NOT NULL,
    content_type_id      VARCHAR2(10)   NOT NULL,
    date_key             NUMBER(8)      NOT NULL,
    hour_key             NUMBER(2)      NOT NULL,
    platform             VARCHAR2(25)   NOT NULL,
    title                VARCHAR2(250),
    duration_sec         NUMBER(6),
    views                NUMBER(12),
    likes                NUMBER(12),
    comments             NUMBER(12),
    shares               NUMBER(12),
    saves                NUMBER(12),
    total_interactions   NUMBER(12),
    engagement_rate_pct  NUMBER(10, 4),
    post_status          VARCHAR2(20)   NOT NULL,
    is_deleted           NUMBER(1)      DEFAULT 0 NOT NULL CHECK (is_deleted IN (0, 1)),
    is_zero_view         NUMBER(1)      DEFAULT 0 NOT NULL CHECK (is_zero_view IN (0, 1)),
    is_viral_outlier     NUMBER(1)      DEFAULT 0 NOT NULL CHECK (is_viral_outlier IN (0, 1)),
    CONSTRAINT fk_fact_creator       FOREIGN KEY (creator_id)      REFERENCES dim_creator (creator_id),
    CONSTRAINT fk_fact_content_type  FOREIGN KEY (content_type_id) REFERENCES dim_content_type (content_type_id),
    CONSTRAINT fk_fact_date          FOREIGN KEY (date_key)        REFERENCES dim_date (date_key),
    CONSTRAINT fk_fact_time_slot     FOREIGN KEY (hour_key)        REFERENCES dim_time_slot (hour_key)
);

-- Supporting indexes for BI slicing and time-slot aggregations
CREATE INDEX idx_fact_creator      ON fact_post_engagement (creator_id);
CREATE INDEX idx_fact_content_type ON fact_post_engagement (content_type_id);
CREATE INDEX idx_fact_date         ON fact_post_engagement (date_key);
CREATE INDEX idx_fact_hour         ON fact_post_engagement (hour_key);
CREATE INDEX idx_fact_plat_status  ON fact_post_engagement (platform, is_deleted, is_viral_outlier);
