# Sports & Entertainment Social Media Engagement Analysis

An end-to-end analytics project evaluating post-level engagement across **YouTube**, **Instagram**, and **TikTok** channels in sports and entertainment (women's cricket, tennis & badminton, football, athletics, pop music tours, film & awards, celebrity interviews, and choreography).

The workflow starts with raw post exports in **Python**, models a 5-table star schema in **Oracle SQL**, verifies engagement rate parity across 10 sample posts, and surfaces interactive slicing and drill-down views in **Power BI** (plus a standalone offline browser dashboard).

---

## Engagement Rate Formula & Edge-Case Rules

$$\text{Engagement Rate (\%)} = \frac{\text{Likes} + \text{Comments} + \text{Shares} + \text{Saves}}{\text{NULLIF}(\text{Views}, 0)} \times 100$$

Real social exports rarely arrive clean. This pipeline handles four edge cases explicitly:
- **Duplicates**: 15 repeated `post_id` records dropped on ingestion.
- **Deleted / Removed Posts**: 18 deleted records flagged (`is_deleted = 1`) and excluded from engagement rate calculations.
- **Corrupted Metrics**: 3 rows with negative counts or `likes > views` quarantined to [`data/cleaned/posts_excluded_audit.csv`](data/cleaned/posts_excluded_audit.csv).
- **Zero-View Posts**: 14 active posts with `views = 0` retained for publishing hygiene tracking with `engagement_rate_pct = NULL` (avoiding division-by-zero errors or artificial `0%` skew).
- **Viral Outliers**: 10 breakout clips (`views >= 500,000`) flagged (`is_viral_outlier = 1`) so typical uploads can be evaluated independently from viral spikes.

---

## Key Findings (1,150 Active Valid Posts · 89.50M Views)

- **Top Content Type**: **Live Q&A / Fan AMA** ranks #1 at **9.76% median engagement rate** (`10.11%` mean), ahead of **Challenge & Trend Edits** (`7.93%`) and **Behind-the-Scenes Vlogs** (`7.26%`). Meanwhile, **Short Highlight Reels** generate the highest reach (**32.99M views**, 36.9% of total views).
- **Best Posting Day & Hour**: **Saturday** (`7.62%` median ER) and **21:00 / 9 PM** (`7.84%` median ER) perform strongest overall. Among qualified day-hour slots (`>= 5` posts), **Saturday at 21:00** leads at **10.11% median ER** (vs. **Tuesday at 09:00** at **3.33%**).
- **Viral Outlier Impact**: Just **10 viral posts** (`0.9%` of active uploads) account for **26.4% of all views** (`23.61M`) and average **13.06% ER**, demonstrating why median engagement rate (`6.10%`) is a steadier benchmark than weighted ER (`8.21%`).
- **10-Post Verification**: Manual math, Python, and Oracle SQL match to 4 decimal places across all 10 audit posts (details in [`docs/engagement_verification_10_posts.md`](docs/engagement_verification_10_posts.md)).

---

## Star Schema Architecture

![Star Schema Diagram](docs/star_schema_diagram.png)

## Visual Highlights

| Content Type Ranking | Day & Hour Timing Heatmap |
|---|---|
| ![Content Type Ranking](reports/figures/engagement_by_content_type.png) | ![Posting Heatmap](reports/figures/posting_day_hour_heatmap.png) |

---

## Repository Structure

```text
social_media_engagement_analysis/
├── dashboard/
│   └── index.html                        # Offline interactive dashboard preview
├── data/
│   ├── raw/sports_entertainment_posts_raw.csv
│   ├── cleaned/
│   │   ├── posts_all_standardized.csv    # 1,185 deduplicated rows (incl. audit flags)
│   │   ├── posts_cleaned.csv             # 1,164 active + zero-view rows
│   │   └── posts_excluded_audit.csv      # 21 deleted / corrupted rows
│   └── star_schema/                      # Power BI & Oracle DW CSV exports
├── docs/
│   ├── problem_statement_and_kpis.md
│   ├── star_schema_diagram.png
│   ├── data_quality_report.md
│   ├── engagement_verification_10_posts.md
│   ├── insights_summary.md
│   └── demo_video_script.md
├── notebooks/
│   └── 01_data_cleaning_and_eda.ipynb
├── powerbi/
│   ├── rose_plum_editorial_theme.json    # Custom Power BI palette
│   ├── dax_measures.dax                  # All KPI & ranking DAX formulas
│   ├── power_query_import.pq             # Power Query M starter script
│   └── build_pbix_guide.md               # Step-by-step .pbix assembly guide
├── reports/
│   ├── 10_post_verification.csv
│   ├── data_quality_metrics.json
│   └── figures/                          # Saved matplotlib/seaborn charts
├── scripts/
│   ├── clean_posts.py                    # Data cleaning & star-schema builder
│   └── generate_visuals.py               # Charts & star-schema diagram generator
└── sql/oracle/
    ├── 01_ddl_star_schema.sql            # Oracle tables, constraints & indexes
    ├── 02_load_data.sql                  # SQL*Loader & staging MERGE load
    ├── 03_engagement_queries.sql         # KPIs, 10-post check, rankings, timing
    ├── 04_analytics_views.sql            # Reporting views for BI
    └── ctl/                              # SQL*Loader control files
```

---

## How to Run

1. **Python Cleaning & Star Schema Export**
   ```bash
   python scripts/clean_posts.py
   python scripts/generate_visuals.py
   ```
2. **Oracle SQL Setup**
   Run `sql/oracle/01_ddl_star_schema.sql`, load the CSVs via `sqlldr` using `sql/oracle/ctl/*.ctl` (or staging load in `02_load_data.sql`), then execute `03_engagement_queries.sql` and `04_analytics_views.sql`.
3. **Dashboard Preview & Power BI**
   - Open `dashboard/index.html` directly in any browser for interactive filtering, drill-down, and heatmap inspection.
   - Follow [`powerbi/build_pbix_guide.md`](powerbi/build_pbix_guide.md) in Power BI Desktop to save `Sports_Entertainment_Engagement.pbix` with the custom theme and DAX measures.
