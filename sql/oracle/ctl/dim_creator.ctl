OPTIONS (SKIP=1, ERRORS=50)
LOAD DATA
INFILE 'data/star_schema/dim_creator.csv'
TRUNCATE INTO TABLE dim_creator
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    creator_id,
    creator_name,
    category,
    country,
    follower_count,
    follower_tier
)
