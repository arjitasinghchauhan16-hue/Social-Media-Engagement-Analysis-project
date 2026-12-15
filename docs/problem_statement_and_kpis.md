# Problem Statement and KPI Definitions

## 1. Problem Statement
Sports and entertainment creators publish across multiple formats—short highlights, behind-the-scenes vlogs, live Q&As, interviews, and static promos—without a single clean view of what actually drives audience interaction. Raw platform exports also carry messy formatting, duplicate post IDs, deleted uploads, zero-view drafts, and rare viral spikes that distort simple averages.

This project builds a repeatable cleaning and reporting workflow across **Python**, **Oracle SQL**, and **Power BI** to answer four practical questions:
1. **Which content formats earn the highest consistent engagement**, rather than just occasional passive views?
2. **Which day of the week and hour of the day** produce the strongest engagement rate?
3. **How strongly do viral outlier posts skew headline averages** compared to typical uploads?
4. **How should deleted posts and zero-view posts be handled** so engagement metrics stay accurate and auditable?

---

## 2. Primary Engagement Rate Formula

Because the dataset spans video-heavy channels (YouTube, Instagram Reels, TikTok), **views** serve as the consistent exposure denominator across all posts:

$$\text{Engagement Rate (\%)} = \frac{\text{Likes} + \text{Comments} + \text{Shares} + \text{Saves}}{\text{Views}} \times 100$$

Where:
- `total_interactions = likes + comments + shares + saves`
- Division is protected via `NULLIF(views, 0)` in SQL and `DIVIDE(..., ..., BLANK())` in DAX.

---

## 3. Edge-Case Handling Rules

| Edge Case | Detection Rule | Treatment in Pipeline |
|---|---|---|
| **Duplicate rows** | Repeated `post_id` in raw CSV | Keep first record; drop 15 duplicates during Python ingestion. |
| **Deleted / removed posts** | `post_status IN ('deleted', 'removed')` | Flag `is_deleted = 1`; quarantine from `posts_cleaned.csv`, filter `WHERE is_deleted = 0` in SQL views and DAX measures. |
| **Corrupted metrics** | Negative counts or `likes > views` when `views > 0` | Flag `is_corrupted = 1`; quarantine in `posts_excluded_audit.csv` and exclude from fact table load. |
| **Zero-view posts** | Active post with `views = 0` | Retain with `is_zero_view = 1` for operational tracking, but assign `engagement_rate_pct = NULL` so zero-view drafts never divide by zero or pull down averages. |
| **Viral outliers** | Active post with `views >= 500,000` (above extreme Tukey fence `Q3 + 3 * IQR` of `221,774`) | Keep in active metrics with `is_viral_outlier = 1` so analysts can compare **median ER** and **mean ER (with vs. without outliers)**. |

---

## 4. Core KPI Definitions

| KPI Name | Formula / Logic | Why It Matters |
|---|---|---|
| **Active Valid Posts** | Count of posts where `is_deleted = 0` and `views > 0` | Baseline denominator for post-level performance comparisons. |
| **Median Engagement Rate (%)** | 50th percentile of post-level `engagement_rate_pct` | Primary ranking metric; stays stable even when 10 viral outliers spike. |
| **Mean Engagement Rate (%)** | Arithmetic average of `engagement_rate_pct` across active posts | Useful alongside median to measure right-skew from viral hits. |
| **Weighted Engagement Rate (%)** | `(SUM(total_interactions) / SUM(views)) * 100` | Reflects overall portfolio efficiency weighted by view volume. |
| **Viral View Share (%)** | `(SUM(views WHERE is_viral_outlier = 1) / SUM(views)) * 100` | Quantifies channel reliance on rare breakout clips vs. steady uploads. |
| **Zero-View & Deleted Counts** | Counts of `is_zero_view = 1` and `is_deleted = 1` | Tracks upload/publishing hygiene without polluting rate KPIs. |
