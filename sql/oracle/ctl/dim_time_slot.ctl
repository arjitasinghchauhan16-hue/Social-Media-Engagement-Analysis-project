OPTIONS (SKIP=1, ERRORS=50)
LOAD DATA
INFILE 'data/star_schema/dim_time_slot.csv'
TRUNCATE INTO TABLE dim_time_slot
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    hour_key,
    hour_label,
    day_part,
    is_prime_evening
)
