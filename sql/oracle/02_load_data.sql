-- ============================================================================
-- 02_load_data.sql
-- Loads star-schema tables from cleaned CSVs (via SQL*Loader or External Tables)
-- and demonstrates transforming staging data into fact_post_engagement with
-- Oracle safe division and edge-case flagging.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- OPTION A: Load star-schema CSVs directly using Oracle SQL*Loader (sqlldr)
-- Run from project root after creating schema with 01_ddl_star_schema.sql:
--
--   sqlldr userid=user/pass@orclpdb control=sql/oracle/ctl/dim_creator.ctl
--   sqlldr userid=user/pass@orclpdb control=sql/oracle/ctl/dim_content_type.ctl
--   sqlldr userid=user/pass@orclpdb control=sql/oracle/ctl/dim_date.ctl
--   sqlldr userid=user/pass@orclpdb control=sql/oracle/ctl/dim_time_slot.ctl
--   sqlldr userid=user/pass@orclpdb control=sql/oracle/ctl/fact_post_engagement.ctl
--
-- Companion .ctl files are saved under sql/oracle/ctl/.
-- ----------------------------------------------------------------------------

-- ----------------------------------------------------------------------------
-- OPTION B: Populate star schema from stg_social_posts inside Oracle SQL
-- (Useful when loading data/cleaned/posts_all_standardized.csv into staging)
-- ----------------------------------------------------------------------------

-- 1. Load dim_time_slot (24 deterministic hour buckets)
MERGE INTO dim_time_slot tgt
USING (
    SELECT
        LEVEL - 1 AS hour_key,
        LPAD(LEVEL - 1, 2, '0') || ':00' AS hour_label,
        CASE
            WHEN LEVEL - 1 BETWEEN 5 AND 11  THEN 'Morning (05-11)'
            WHEN LEVEL - 1 BETWEEN 12 AND 16 THEN 'Afternoon (12-16)'
            WHEN LEVEL - 1 BETWEEN 17 AND 21 THEN 'Evening Peak (17-21)'
            ELSE 'Late Night (22-04)'
        END AS day_part,
        CASE WHEN LEVEL - 1 BETWEEN 18 AND 22 THEN 1 ELSE 0 END AS is_prime_evening
    FROM dual
    CONNECT BY LEVEL <= 24
) src
ON (tgt.hour_key = src.hour_key)
WHEN NOT MATCHED THEN
    INSERT (hour_key, hour_label, day_part, is_prime_evening)
    VALUES (src.hour_key, src.hour_label, src.day_part, src.is_prime_evening);

-- 2. Load dim_creator from staging
MERGE INTO dim_creator tgt
USING (
    SELECT DISTINCT
        creator_id,
        creator_name,
        category,
        country,
        follower_count,
        CASE
            WHEN follower_count <= 350000 THEN 'Mid-Tier (250K-350K)'
            WHEN follower_count <= 600000 THEN 'Established (350K-600K)'
            ELSE 'Flagship (600K+)'
        END AS follower_tier
    FROM stg_social_posts
) src
ON (tgt.creator_id = src.creator_id)
WHEN NOT MATCHED THEN
    INSERT (creator_id, creator_name, category, country, follower_count, follower_tier)
    VALUES (src.creator_id, src.creator_name, src.category, src.country, src.follower_count, src.follower_tier);

-- 3. Load dim_date from staging
MERGE INTO dim_date tgt
USING (
    SELECT DISTINCT
        TO_NUMBER(REPLACE(post_date, '-', '')) AS date_key,
        TO_DATE(post_date, 'YYYY-MM-DD')       AS post_date,
        post_year,
        post_quarter,
        post_month_num,
        post_month_name,
        day_of_week_num,
        day_name,
        is_weekend
    FROM stg_social_posts
) src
ON (tgt.date_key = src.date_key)
WHEN NOT MATCHED THEN
    INSERT (date_key, post_date, post_year, post_quarter, post_month_num, post_month_name, day_of_week_num, day_name, is_weekend)
    VALUES (src.date_key, src.post_date, src.post_year, src.post_quarter, src.post_month_num, src.post_month_name, src.day_of_week_num, src.day_name, src.is_weekend);

-- 4. Load dim_content_type from staging
MERGE INTO dim_content_type tgt
USING (
    SELECT
        'CT' || LPAD(ROW_NUMBER() OVER (ORDER BY content_type), 2, '0') AS content_type_id,
        content_type AS content_type_name,
        CASE
            WHEN content_type IN ('Short Highlight Reel', 'Challenge & Trend Edit') THEN 'Short-Form Video'
            WHEN content_type = 'Live Q&A / Fan AMA' THEN 'Interactive Live'
            WHEN content_type = 'Static Poster / Carousel' THEN 'Static / Carousel'
            ELSE 'Long-Form / Mid-Form'
        END AS format_group
    FROM (SELECT DISTINCT content_type FROM stg_social_posts)
) src
ON (tgt.content_type_name = src.content_type_name)
WHEN NOT MATCHED THEN
    INSERT (content_type_id, content_type_name, format_group)
    VALUES (src.content_type_id, src.content_type_name, src.format_group);

-- 5. Populate fact_post_engagement excluding corrupted records,
--    preserving zero-view and deleted posts with explicit flags & safe ER SQL
MERGE INTO fact_post_engagement tgt
USING (
    SELECT
        s.post_id,
        s.creator_id,
        ct.content_type_id,
        TO_NUMBER(REPLACE(s.post_date, '-', '')) AS date_key,
        s.post_hour AS hour_key,
        s.platform,
        s.title,
        s.duration_sec,
        s.views,
        s.likes,
        s.comments,
        s.shares,
        s.saves,
        CASE
            WHEN s.is_deleted = 0 THEN NVL(s.likes, 0) + NVL(s.comments, 0) + NVL(s.shares, 0) + NVL(s.saves, 0)
            ELSE NULL
        END AS total_interactions,
        CASE
            WHEN s.is_deleted = 0 AND NVL(s.views, 0) > 0 THEN
                ROUND(
                    ((NVL(s.likes, 0) + NVL(s.comments, 0) + NVL(s.shares, 0) + NVL(s.saves, 0))
                    / NULLIF(s.views, 0)) * 100,
                    4
                )
            ELSE NULL
        END AS engagement_rate_pct,
        s.post_status,
        s.is_deleted,
        s.is_zero_view,
        s.is_viral_outlier
    FROM stg_social_posts s
    JOIN dim_content_type ct
      ON ct.content_type_name = s.content_type
    WHERE s.is_corrupted = 0
) src
ON (tgt.post_id = src.post_id)
WHEN NOT MATCHED THEN
    INSERT (
        post_id, creator_id, content_type_id, date_key, hour_key,
        platform, title, duration_sec, views, likes, comments, shares, saves,
        total_interactions, engagement_rate_pct, post_status,
        is_deleted, is_zero_view, is_viral_outlier
    )
    VALUES (
        src.post_id, src.creator_id, src.content_type_id, src.date_key, src.hour_key,
        src.platform, src.title, src.duration_sec, src.views, src.likes, src.comments, src.shares, src.saves,
        src.total_interactions, src.engagement_rate_pct, src.post_status,
        src.is_deleted, src.is_zero_view, src.is_viral_outlier
    );

COMMIT;
