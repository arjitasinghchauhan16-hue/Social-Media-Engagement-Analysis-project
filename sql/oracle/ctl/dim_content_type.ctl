OPTIONS (SKIP=1, ERRORS=50)
LOAD DATA
INFILE 'data/star_schema/dim_content_type.csv'
TRUNCATE INTO TABLE dim_content_type
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    content_type_id,
    content_type_name,
    format_group
)
