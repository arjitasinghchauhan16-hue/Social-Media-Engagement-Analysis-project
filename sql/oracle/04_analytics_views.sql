-- ============================================================================
-- 04_analytics_views.sql
-- Reusable Oracle views for reporting & Power BI DirectQuery / Import
-- ============================================================================

-- 1. Active Post Engagement (excludes deleted posts, keeps zero-view rows with NULL ER)
CREATE OR REPLACE VIEW vw_active_post_engagement AS
SELECT
    f.post_id,
    f.platform,
    c.creator_id,
    c.creator_name,
    c.category,
    c.country,
    c.follower_tier,
    ct.content_type_name,
    ct.format_group,
    d.post_date,
    d.post_year,
    d.post_quarter,
    d.post_month_num,
    d.post_month_name,
    d.day_of_week_num,
    d.day_name,
    d.is_weekend,
    t.hour_key,
    t.hour_label,
    t.day_part,
    f.title,
    f.duration_sec,
    f.views,
    f.likes,
    f.comments,
    f.shares,
    f.saves,
    f.total_interactions,
    CASE
        WHEN NVL(f.views, 0) > 0 THEN
            ROUND((f.total_interactions / NULLIF(f.views, 0)) * 100, 4)
        ELSE NULL
    END AS engagement_rate_pct,
    f.is_zero_view,
    f.is_viral_outlier
FROM fact_post_engagement f
JOIN dim_creator c       ON f.creator_id = c.creator_id
JOIN dim_content_type ct ON f.content_type_id = ct.content_type_id
JOIN dim_date d          ON f.date_key = d.date_key
JOIN dim_time_slot t     ON f.hour_key = t.hour_key
WHERE f.is_deleted = 0;


-- 2. Content Type Ranking View
CREATE OR REPLACE VIEW vw_content_type_ranking AS
SELECT
    RANK() OVER (ORDER BY MEDIAN(engagement_rate_pct) DESC) AS er_rank,
    content_type_name,
    format_group,
    COUNT(*)                                                AS active_posts,
    SUM(views)                                              AS total_views,
    ROUND(MEDIAN(views), 0)                                 AS median_views,
    ROUND(MEDIAN(engagement_rate_pct), 4)                   AS median_er_pct,
    ROUND(AVG(engagement_rate_pct), 4)                      AS mean_er_pct,
    ROUND((SUM(total_interactions) / NULLIF(SUM(views), 0)) * 100, 4) AS weighted_er_pct
FROM vw_active_post_engagement
WHERE views > 0
GROUP BY content_type_name, format_group;


-- 3. Posting Day & Hour Heatmap View
CREATE OR REPLACE VIEW vw_posting_time_heatmap AS
SELECT
    day_of_week_num,
    day_name,
    hour_key,
    hour_label,
    day_part,
    COUNT(*)                                AS post_count,
    ROUND(MEDIAN(views), 0)                 AS median_views,
    ROUND(MEDIAN(engagement_rate_pct), 4)   AS median_er_pct,
    ROUND(AVG(engagement_rate_pct), 4)      AS mean_er_pct
FROM vw_active_post_engagement
WHERE views > 0
GROUP BY day_of_week_num, day_name, hour_key, hour_label, day_part;


-- 4. Viral Outlier Summary View
CREATE OR REPLACE VIEW vw_viral_outlier_summary AS
SELECT
    is_viral_outlier,
    CASE WHEN is_viral_outlier = 1 THEN 'Viral Outlier' ELSE 'Typical Post' END AS post_tier,
    COUNT(*)                                AS post_count,
    SUM(views)                              AS total_views,
    SUM(total_interactions)                 AS total_interactions,
    ROUND(MEDIAN(views), 0)                 AS median_views,
    ROUND(MEDIAN(engagement_rate_pct), 4)   AS median_er_pct,
    ROUND(AVG(engagement_rate_pct), 4)      AS mean_er_pct
FROM vw_active_post_engagement
WHERE views > 0
GROUP BY is_viral_outlier;


-- 5. 10-Post Formula Audit View
CREATE OR REPLACE VIEW vw_10_post_audit AS
SELECT
    f.post_id,
    f.platform,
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
    END AS sql_calculated_er_pct,
    f.is_zero_view,
    f.is_deleted,
    f.is_viral_outlier
FROM fact_post_engagement f
JOIN dim_content_type ct ON f.content_type_id = ct.content_type_id
WHERE f.post_id IN (
    'POST-00005', 'POST-00010', 'POST-00015', 'POST-00019', 'POST-00021',
    'POST-00026', 'POST-00031', 'POST-00043', 'POST-00051', 'POST-00061'
);
