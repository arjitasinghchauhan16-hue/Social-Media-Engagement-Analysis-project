OPTIONS (SKIP=1, ERRORS=50)
LOAD DATA
INFILE 'data/star_schema/dim_date.csv'
TRUNCATE INTO TABLE dim_date
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    date_key,
    post_date DATE "YYYY-MM-DD",
    post_year,
    post_quarter,
    post_month_num,
    post_month_name,
    day_of_week_num,
    day_name,
    is_weekend
)
