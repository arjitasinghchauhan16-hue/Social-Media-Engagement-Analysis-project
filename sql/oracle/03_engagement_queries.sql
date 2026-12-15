-- ============================================================================
-- 03_engagement_queries.sql
-- Oracle SQL analytical queries for Engagement Rate, 10-Post Verification,
-- Best Posting Day & Hour, Content Type Ranking, and Viral Outlier Impact.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Dataset Hygiene & Headline Engagement KPIs
-- ----------------------------------------------------------------------------
SELECT
    COUNT(*)                                                                  AS total_fact_rows,
    SUM(CASE WHEN is_deleted = 1 THEN 1 ELSE 0 END)                           AS deleted_posts,
    SUM(CASE WHEN is_deleted = 0 AND is_zero_view = 1 THEN 1 ELSE 0 END)      AS zero_view_posts,
    SUM(CASE WHEN is_deleted = 0 AND views > 0 THEN 1 ELSE 0 END)             AS active_valid_posts,
    SUM(CASE WHEN is_deleted = 0 AND is_viral_outlier = 1 THEN 1 ELSE 0 END)  AS viral_outlier_posts,
    SUM(CASE WHEN is_deleted = 0 AND views > 0 THEN views ELSE 0 END)         AS total_active_views,
    SUM(CASE WHEN is_deleted = 0 AND views > 0 THEN total_interactions ELSE 0 END) AS total_active_interactions,
    ROUND(
        (SUM(CASE WHEN is_deleted = 0 AND views > 0 THEN total_interactions ELSE 0 END)
        / NULLIF(SUM(CASE WHEN is_deleted = 0 AND views > 0 THEN views ELSE 0 END), 0)) * 100,
        4
    )                                                                         AS weighted_er_pct,
    ROUND(AVG(CASE WHEN is_deleted = 0 AND views > 0 THEN engagement_rate_pct END), 4)
                                                                              AS mean_er_pct,
    ROUND(MEDIAN(CASE WHEN is_deleted = 0 AND views > 0 THEN engagement_rate_pct END), 4)
                                                                              AS median_er_pct
FROM fact_post_engagement;


-- ----------------------------------------------------------------------------
-- 2. 10-Post Engagement Rate Formula Verification
--    Recalculates ER in SQL with NULLIF(views, 0) and checks parity vs stored ER
-- ----------------------------------------------------------------------------
SELECT
    f.post_id,
    f.platform,
    c.category,
    ct.content_type_name,
    f.post_status,
    f.views,
    f.likes,
    f.comments,
    f.shares,
    f.saves,
    f.total_interactions,
    f.engagement_rate_pct AS stored_er_pct,
    CASE
        WHEN f.is_deleted = 0 AND NVL(f.views, 0) > 0 THEN
            ROUND(
                ((NVL(f.likes, 0) + NVL(f.comments, 0) + NVL(f.shares, 0) + NVL(f.saves, 0))
                / NULLIF(f.views, 0)) * 100,
                4
            )
        ELSE NULL
    END AS sql_recalculated_er_pct,
    f.is_zero_view,
    f.is_deleted,
    f.is_viral_outlier
FROM fact_post_engagement f
JOIN dim_creator c       ON f.creator_id = c.creator_id
JOIN dim_content_type ct ON f.content_type_id = ct.content_type_id
WHERE f.post_id IN (
    'POST-00005', 'POST-00010', 'POST-00015', 'POST-00019', 'POST-00021',
    'POST-00026', 'POST-00031', 'POST-00043', 'POST-00051', 'POST-00061'
)
ORDER BY f.post_id;


-- ----------------------------------------------------------------------------
-- 3. Top Content Types Ranked by Median & Mean Engagement Rate
-- ----------------------------------------------------------------------------
SELECT
    RANK() OVER (ORDER BY MEDIAN(f.engagement_rate_pct) DESC) AS er_rank,
    ct.content_type_name,
    ct.format_group,
    COUNT(*)                                                   AS active_posts,
    SUM(f.views)                                               AS total_views,
    ROUND(MEDIAN(f.views), 0)                                  AS median_views,
    ROUND(MEDIAN(f.engagement_rate_pct), 4)                    AS median_er_pct,
    ROUND(AVG(f.engagement_rate_pct), 4)                       AS mean_er_pct,
    ROUND((SUM(f.total_interactions) / NULLIF(SUM(f.views), 0)) * 100, 4) AS weighted_er_pct
FROM fact_post_engagement f
JOIN dim_content_type ct ON f.content_type_id = ct.content_type_id
WHERE f.is_deleted = 0
  AND f.views > 0
GROUP BY ct.content_type_name, ct.format_group
ORDER BY median_er_pct DESC;


-- ----------------------------------------------------------------------------
-- 4. Best Posting Day & Hour Analysis (Minimum 5 Posts per Slot)
-- ----------------------------------------------------------------------------
WITH slot_stats AS (
    SELECT
        d.day_of_week_num,
        d.day_name,
        t.hour_key,
        t.hour_label,
        t.day_part,
        COUNT(*)                                AS post_count,
        ROUND(MEDIAN(f.views), 0)               AS median_views,
        ROUND(MEDIAN(f.engagement_rate_pct), 4) AS median_er_pct,
        ROUND(AVG(f.engagement_rate_pct), 4)    AS mean_er_pct
    FROM fact_post_engagement f
    JOIN dim_date d      ON f.date_key = d.date_key
    JOIN dim_time_slot t ON f.hour_key = t.hour_key
    WHERE f.is_deleted = 0
      AND f.views > 0
    GROUP BY d.day_of_week_num, d.day_name, t.hour_key, t.hour_label, t.day_part
    HAVING COUNT(*) >= 5
)
SELECT
    DENSE_RANK() OVER (ORDER BY median_er_pct DESC) AS slot_rank,
    day_name,
    hour_label,
    day_part,
    post_count,
    median_views,
    median_er_pct,
    mean_er_pct
FROM slot_stats
ORDER BY slot_rank, post_count DESC
FETCH FIRST 15 ROWS ONLY;


-- ----------------------------------------------------------------------------
-- 5. Standalone Day-of-Week and Hour-of-Day Rankings
-- ----------------------------------------------------------------------------
SELECT
    RANK() OVER (ORDER BY MEDIAN(f.engagement_rate_pct) DESC) AS day_rank,
    d.day_name,
    COUNT(*)                                                   AS post_count,
    ROUND(MEDIAN(f.engagement_rate_pct), 4)                    AS median_er_pct,
    ROUND(AVG(f.engagement_rate_pct), 4)                       AS mean_er_pct
FROM fact_post_engagement f
JOIN dim_date d ON f.date_key = d.date_key
WHERE f.is_deleted = 0 AND f.views > 0
GROUP BY d.day_of_week_num, d.day_name
ORDER BY median_er_pct DESC;

SELECT
    RANK() OVER (ORDER BY MEDIAN(f.engagement_rate_pct) DESC) AS hour_rank,
    t.hour_label,
    t.day_part,
    COUNT(*)                                                   AS post_count,
    ROUND(MEDIAN(f.engagement_rate_pct), 4)                    AS median_er_pct,
    ROUND(AVG(f.engagement_rate_pct), 4)                       AS mean_er_pct
FROM fact_post_engagement f
JOIN dim_time_slot t ON f.hour_key = t.hour_key
WHERE f.is_deleted = 0 AND f.views > 0
GROUP BY t.hour_key, t.hour_label, t.day_part
ORDER BY median_er_pct DESC;


-- ----------------------------------------------------------------------------
-- 6. Viral Outlier Impact Comparison (Typical vs Viral Posts)
-- ----------------------------------------------------------------------------
SELECT
    CASE WHEN is_viral_outlier = 1 THEN 'Viral Outlier (>=500K views)' ELSE 'Typical Active Post' END AS segment,
    COUNT(*)                                AS post_count,
    ROUND((COUNT(*) / SUM(COUNT(*)) OVER ()) * 100, 2) AS pct_of_posts,
    SUM(views)                              AS total_views,
    ROUND((SUM(views) / SUM(SUM(views)) OVER ()) * 100, 2) AS pct_of_total_views,
    ROUND(MEDIAN(views), 0)                 AS median_views,
    ROUND(MEDIAN(engagement_rate_pct), 4)   AS median_er_pct,
    ROUND(AVG(engagement_rate_pct), 4)      AS mean_er_pct
FROM fact_post_engagement
WHERE is_deleted = 0 AND views > 0
GROUP BY is_viral_outlier
ORDER BY is_viral_outlier DESC;


-- ----------------------------------------------------------------------------
-- 7. Platform & Category Performance Matrix
-- ----------------------------------------------------------------------------
SELECT
    f.platform,
    c.category,
    COUNT(*)                                AS active_posts,
    SUM(f.views)                            AS total_views,
    ROUND(MEDIAN(f.engagement_rate_pct), 4) AS median_er_pct,
    ROUND(AVG(f.engagement_rate_pct), 4)    AS mean_er_pct
FROM fact_post_engagement f
JOIN dim_creator c ON f.creator_id = c.creator_id
WHERE f.is_deleted = 0 AND f.views > 0
GROUP BY f.platform, c.category
ORDER BY median_er_pct DESC;
