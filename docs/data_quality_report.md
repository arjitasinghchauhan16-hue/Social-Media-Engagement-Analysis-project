# Data Quality Report

Cleaning script: [`scripts/clean_posts.py`](../scripts/clean_posts.py)  
Raw input: [`data/raw/sports_entertainment_posts_raw.csv`](../data/raw/sports_entertainment_posts_raw.csv)  
Excluded audit log: [`data/cleaned/posts_excluded_audit.csv`](../data/cleaned/posts_excluded_audit.csv)

## 1. Record Reconciliation Summary

| Stage / Bucket | Row Count | Notes |
|---|---:|---|
| Raw CSV input | **1,200** | Mixed date formats, raw platform aliases, comma-formatted numbers |
| Duplicate `post_id` rows removed | **-15** | Exact/repeated exports deduplicated keeping first occurrence |
| Deduplicated post records | **1,185** | Unique post IDs |
| Deleted / removed posts | **18** | `post_status = 'deleted'` (e.g., `[Deleted Video]`, partial nulls) |
| Corrupted metric rows | **3** | Negative `views`/`likes` (2 rows) or impossible `likes > views` (1 row) |
| **Fact table load (`fact_post_engagement`)** | **1,182** | Deduplicated non-corrupted rows (retains `is_deleted` flag for audit) |
| Zero-view active posts (`views = 0`) | **14** | Retained in `posts_cleaned.csv` with `engagement_rate_pct = NULL` |
| **Active valid posts (`views > 0`)** | **1,150** | Used for engagement rate rankings and time-slot comparisons |
| — Typical active posts (`views < 500K`) | **1,140** | Core recurring publishing performance |
| — Viral outlier posts (`views >= 500K`) | **10** | Breakout sports/entertainment clips flagged `is_viral_outlier = 1` |

---

## 2. Standardization Rules Applied

1. **Platform Normalization**: Collapsed 11 raw variants (`YT`, `youtube`, `YouTube Shorts`, `IG Reels`, `Instagram Reels`, `Tik Tok`, etc.) into three canonical channels: `YouTube` (589 deduplicated rows), `Instagram` (335), and `TikTok` (261).
2. **Timestamp Parsing**: Parsed both ISO timestamps (`YYYY-MM-DD HH:MM:SS`) and day-first exports (`DD/MM/YYYY HH:MM`) into unified ISO timestamps (`published_at_iso`) and integer `date_key` / `hour_key` foreign keys.
3. **Numeric Casting**: Stripped thousands separators (e.g., `"48,120"`) and cast `views`, `likes`, `comments`, `shares`, `saves`, and `duration_sec` to nullable integers (`Int64`).
4. **Whitespace Cleanup**: Trimmed leading/trailing spaces on `title`, `hashtags`, and `creator_name`.

---

## 3. Outlier Threshold Calibration

On the 1,150 active valid posts:
- **Q1 Views**: `28,363.75`
- **Q3 Views**: `76,716.25`
- **IQR**: `48,352.50`
- **Extreme Tukey Upper Fence (`Q3 + 3 * IQR`)**: `221,773.75`
- **99th Percentile Views**: `291,418.23`
- **Applied Viral Threshold**: `>= 500,000` views (captures the 10 unmistakable breakout posts ranging from 1.24M to 3.42M views without misclassifying regular high-performing uploads).

---

## 4. Parity Verification

- **10-Post Formula Audit**: 10/10 sample posts matched between manual formula calculation, Python (`scripts/clean_posts.py`), and SQL (`NULLIF` calculation).
- **Division-by-Zero Guard**: Verified 0 `Inf` or `#DIV/0!` errors across all 14 zero-view rows and 18 deleted rows.
