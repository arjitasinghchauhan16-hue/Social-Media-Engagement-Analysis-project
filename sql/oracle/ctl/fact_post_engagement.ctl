OPTIONS (SKIP=1, ERRORS=100)
LOAD DATA
INFILE 'data/star_schema/fact_post_engagement.csv'
TRUNCATE INTO TABLE fact_post_engagement
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    post_id,
    creator_id,
    content_type_id,
    date_key,
    hour_key,
    platform,
    title CHAR(250),
    duration_sec,
    views,
    likes,
    comments,
    shares,
    saves,
    total_interactions,
    engagement_rate_pct,
    post_status,
    is_deleted,
    is_zero_view,
    is_viral_outlier
)
