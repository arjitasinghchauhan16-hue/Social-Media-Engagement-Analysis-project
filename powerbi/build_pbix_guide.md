# Power BI Dashboard Build Guide (.pbix)

This guide explains how to assemble `Sports_Entertainment_Engagement.pbix` in Power BI Desktop using the cleaned star-schema CSVs, custom theme, and DAX measures in this folder.

## 1. Load the Star Schema Tables
1. Open **Power BI Desktop** -> **Get Data** -> **Text/CSV**.
2. Load all five files from `data/star_schema/`:
   - `fact_post_engagement.csv`
   - `dim_creator.csv`
   - `dim_content_type.csv`
   - `dim_date.csv`
   - `dim_time_slot.csv`
3. In **Model view**, verify single-direction `1:*` relationships pointing from each dimension to `fact_post_engagement`:
   - `dim_creator[creator_id]` -> `fact_post_engagement[creator_id]`
   - `dim_content_type[content_type_id]` -> `fact_post_engagement[content_type_id]`
   - `dim_date[date_key]` -> `fact_post_engagement[date_key]`
   - `dim_time_slot[hour_key]` -> `fact_post_engagement[hour_key]`
4. In **Data view**, select `dim_date[day_name]` and set **Sort by column** -> `dim_date[day_of_week_num]`, and sort `dim_date[post_month_name]` by `post_year` / `post_month_num`.

## 2. Apply the Custom Theme & Create Measures
1. Go to **View** -> **Themes** -> **Browse for themes** and select `powerbi/rose_plum_editorial_theme.json`.
2. Create a dedicated `_Measures` table (or place measures under `fact_post_engagement`) and copy the DAX formulas from `powerbi/dax_measures.dax`.

## 3. Configure Slicers & Drill-Down Hierarchies
Create two drill-down hierarchies in the Data pane:
- **Calendar Hierarchy (`dim_date`)**: `post_year` -> `post_quarter` -> `post_month_name` -> `day_name`
- **Content Hierarchy**: `dim_content_type[format_group]` -> `dim_content_type[content_type_name]` -> `fact_post_engagement[post_id]`

Add a top/left **Slicer Panel** with:
1. `fact_post_engagement[platform]` (Tile / Chiclet slicer: YouTube, Instagram, TikTok)
2. `dim_creator[category]` (Dropdown: Women's Cricket, Pop Music & Tours, etc.)
3. `dim_content_type[content_type_name]` (Dropdown)
4. `dim_date[post_date]` (Between date range slider)
5. `fact_post_engagement[is_viral_outlier]` (Filter toggle to view Typical vs Viral posts)

## 4. Dashboard Pages & Visuals

### Page 1: Executive Content Performance
- **Top KPI Row (5 Cards)**: `Active Valid Posts` (1,150), `Total Views` (89.5M), `Median Engagement Rate (%)` (6.10%), `Weighted Engagement Rate (%)` (8.21%), `Viral Outlier Posts` (10).
- **Clustered Bar Chart**: `dim_content_type[content_type_name]` on Y-axis, `Median Engagement Rate (%)` on X-axis, with `Mean Engagement Rate (%)` as tooltip/secondary bar. Enable drill-down using the Content Hierarchy.
- **Line & Stacked Column Chart (Drill-Down Enabled)**: X-axis = `Calendar Hierarchy`, Columns = `Total Views`, Line = `Median Engagement Rate (%)`.
- **100% Stacked Bar Chart**: Breakdown of Likes, Comments, Shares, Saves across platforms.

### Page 2: Posting Timing & Outlier Audit
- **Matrix Heatmap**: Rows = `dim_date[day_name]`, Columns = `dim_time_slot[hour_label]`, Values = `Median Engagement Rate (%)` with conditional background color (`#FAF0F4` to `#6B2D5C`).
- **Scatter Plot**: X-axis = `Total Views` (log scale), Y-axis = `Median Engagement Rate (%)`, Legend = `fact_post_engagement[is_viral_outlier]`, Details = `fact_post_engagement[post_id]`.
- **Data Hygiene Table**: Cards/table showing `Zero View Posts` (14) and `Deleted Posts` (18) excluded from rate denominators.

Save the finished workbook as `powerbi/Sports_Entertainment_Engagement.pbix`.
