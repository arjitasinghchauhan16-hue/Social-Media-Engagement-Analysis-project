"""Clean raw social media posts export, flag edge cases, and build star-schema tables.

Usage:
    python scripts/clean_posts.py
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "sports_entertainment_posts_raw.csv"
CLEANED_DIR = ROOT / "data" / "cleaned"
STAR_DIR = ROOT / "data" / "star_schema"
REPORTS_DIR = ROOT / "reports"

PLATFORM_MAP = {
    "youtube": "YouTube",
    "yt": "YouTube",
    "youtube shorts": "YouTube",
    "instagram": "Instagram",
    "ig reels": "Instagram",
    "instagram reels": "Instagram",
    "tiktok": "TikTok",
    "tik tok": "TikTok",
}

DAY_ORDER = [
    "Monday", "Tuesday", "Wednesday", "Thursday",
    "Friday", "Saturday", "Sunday"
]

# 10 representative posts used to audit formula parity across Python, SQL, and Power BI
AUDIT_POST_IDS = [
    "POST-00005",  # Normal Short Highlight Reel
    "POST-00010",  # Behind-the-Scenes Vlog
    "POST-00015",  # Live Q&A / Fan AMA (high engagement)
    "POST-00021",  # Static Poster / Carousel (lower engagement, early morning)
    "POST-00031",  # Celebrity / Athlete Interview
    "POST-00051",  # Challenge & Trend Edit
    "POST-00061",  # Match / Event Breakdown
    "POST-00026",  # Viral outlier: WPL Final Last-Ball Six
    "POST-00019",  # Zero-view edge case (views = 0)
    "POST-00043",  # Deleted post edge case
]


def parse_mixed_timestamp(series: pd.Series) -> pd.Series:
    """Parse ISO and DD/MM/YYYY HH:MM timestamps into pandas datetime."""
    parsed = pd.to_datetime(series, format="%Y-%m-%d %H:%M:%S", errors="coerce")
    mask_missing = parsed.isna()
    if mask_missing.any():
        parsed.loc[mask_missing] = pd.to_datetime(
            series.loc[mask_missing], format="%d/%m/%Y %H:%M", errors="coerce"
        )
    return parsed


def clean_numeric_col(series: pd.Series) -> pd.Series:
    """Strip thousands commas/whitespace and coerce to nullable numeric."""
    cleaned = (
        series.astype(str)
        .str.replace(",", "", regex=False)
        .str.strip()
        .replace({"": np.nan, "nan": np.nan, "None": np.nan})
    )
    return pd.to_numeric(cleaned, errors="coerce")


def assign_day_part(hour: int) -> str:
    if 5 <= hour <= 11:
        return "Morning (05-11)"
    if 12 <= hour <= 16:
        return "Afternoon (12-16)"
    if 17 <= hour <= 21:
        return "Evening Peak (17-21)"
    return "Late Night (22-04)"


def main() -> None:
    CLEANED_DIR.mkdir(parents=True, exist_ok=True)
    STAR_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(RAW_PATH, dtype=str)
    raw_count = len(raw_df)

    # Deduplicate on post_id, keeping first occurrence
    df = raw_df.drop_duplicates(subset=["post_id"], keep="first").copy()
    duplicates_removed = raw_count - len(df)

    # Trim text fields
    for col in ["post_id", "creator_id", "creator_name", "category", "content_type", "title", "hashtags", "country"]:
        df[col] = df[col].fillna("").str.strip()

    # Standardize platform & status
    df["platform_raw"] = df["platform"].fillna("").str.strip()
    df["platform"] = df["platform_raw"].str.lower().map(PLATFORM_MAP).fillna("Other")
    df["post_status"] = df["post_status"].fillna("unknown").str.strip().str.lower()
    df["post_status"] = df["post_status"].replace({"removed": "deleted"})
    df["is_deleted"] = (df["post_status"] == "deleted").astype(int)

    # Parse timestamps and calendar attributes
    df["published_dt"] = parse_mixed_timestamp(df["published_at"])
    df["published_at_iso"] = df["published_dt"].dt.strftime("%Y-%m-%d %H:%M:%S")
    df["post_date"] = df["published_dt"].dt.strftime("%Y-%m-%d")
    df["post_year"] = df["published_dt"].dt.year
    df["post_quarter"] = "Q" + df["published_dt"].dt.quarter.astype(str)
    df["post_month_num"] = df["published_dt"].dt.month
    df["post_month_name"] = df["published_dt"].dt.strftime("%b %Y")
    df["day_of_week_num"] = df["published_dt"].dt.dayofweek + 1  # 1=Mon .. 7=Sun
    df["day_name"] = df["published_dt"].dt.day_name()
    df["post_hour"] = df["published_dt"].dt.hour
    df["day_part"] = df["post_hour"].apply(assign_day_part)
    df["is_weekend"] = df["day_name"].isin(["Saturday", "Sunday"]).astype(int)

    # Clean numeric metric columns
    num_cols = ["duration_sec", "views", "likes", "comments", "shares", "saves", "follower_count"]
    for col in num_cols:
        df[col] = clean_numeric_col(df[col])

    # Flag corrupted rows (negative values or likes > views on non-zero views)
    corrupted_mask = (
        (df["views"] < 0)
        | (df["likes"] < 0)
        | (df["comments"] < 0)
        | (df["shares"] < 0)
        | (df["saves"] < 0)
        | ((df["views"] > 0) & (df["likes"] > df["views"]))
    )
    df["is_corrupted"] = corrupted_mask.fillna(False).astype(int)

    # Zero-view flag among non-deleted, non-corrupted posts
    df["is_zero_view"] = ((df["is_deleted"] == 0) & (df["is_corrupted"] == 0) & (df["views"].fillna(0) == 0)).astype(int)

    # Fill missing engagement counts with 0 only for active non-corrupted records? Keep NULL for deleted!
    df["total_interactions"] = np.where(
        (df["is_deleted"] == 0) & (df["is_corrupted"] == 0),
        df[["likes", "comments", "shares", "saves"]].fillna(0).sum(axis=1),
        np.nan,
    )

    # Cast integer count columns to pandas nullable Int64 so CSV exports have clean integers (no .0 suffix)
    int_cols = [
        "duration_sec", "views", "likes", "comments", "shares", "saves",
        "total_interactions", "follower_count", "post_year", "post_month_num",
        "day_of_week_num", "post_hour"
    ]
    for col in int_cols:
        df[col] = df[col].round(0).astype("Int64")

    # Engagement rate (%) = ((likes + comments + shares + saves) / views) * 100
    # Returns NaN when views == 0, deleted, or corrupted to avoid division-by-zero distortion
    valid_er_mask = (df["is_deleted"] == 0) & (df["is_corrupted"] == 0) & (df["views"] > 0)
    df["engagement_rate_pct"] = np.where(
        valid_er_mask,
        np.round((df["total_interactions"] / df["views"]) * 100.0, 4),
        np.nan,
    )

    # Viral outlier detection using extreme Tukey fence on active views (Q3 + 3 * IQR)
    active_views = df.loc[valid_er_mask, "views"]
    q1_views = float(active_views.quantile(0.25))
    q3_views = float(active_views.quantile(0.75))
    iqr_views = q3_views - q1_views
    extreme_upper_fence = q3_views + 3.0 * iqr_views
    p99_views = float(active_views.quantile(0.99))
    viral_threshold = max(extreme_upper_fence, 500000.0)

    df["is_viral_outlier"] = (
        valid_er_mask & (df["views"] >= viral_threshold)
    ).astype(int)

    # Sort deterministically by post_id
    df = df.sort_values("post_id").reset_index(drop=True)

    # Save standardized full table (for Oracle SQL load that demonstrates SQL-side filtering too)
    standardized_cols = [
        "post_id", "creator_id", "creator_name", "category", "platform",
        "content_type", "title", "hashtags", "published_at_iso", "post_date",
        "post_year", "post_quarter", "post_month_num", "post_month_name",
        "day_of_week_num", "day_name", "post_hour", "day_part", "is_weekend",
        "duration_sec", "views", "likes", "comments", "shares", "saves",
        "total_interactions", "engagement_rate_pct", "post_status",
        "is_deleted", "is_zero_view", "is_corrupted", "is_viral_outlier",
        "country", "follower_count"
    ]
    df[standardized_cols].to_csv(CLEANED_DIR / "posts_all_standardized.csv", index=False)

    # Save clean analytical table (non-deleted, non-corrupted; retains zero-view rows with NULL ER)
    active_plus_zero = df[(df["is_deleted"] == 0) & (df["is_corrupted"] == 0)].copy()
    active_plus_zero[standardized_cols].to_csv(CLEANED_DIR / "posts_cleaned.csv", index=False)

    # Save excluded audit file (deleted + corrupted rows)
    excluded = df[(df["is_deleted"] == 1) | (df["is_corrupted"] == 1)].copy()
    excluded["exclusion_reason"] = np.where(
        excluded["is_deleted"] == 1, "deleted_or_removed_post", "corrupted_negative_or_impossible_metric"
    )
    excluded[standardized_cols + ["exclusion_reason"]].to_csv(
        CLEANED_DIR / "posts_excluded_audit.csv", index=False
    )

    # Build Star Schema tables for Power BI & Oracle DW
    # 1. dim_creator
    dim_creator = (
        df[["creator_id", "creator_name", "category", "country", "follower_count"]]
        .drop_duplicates(subset=["creator_id"])
        .sort_values("creator_id")
        .reset_index(drop=True)
    )
    dim_creator["follower_tier"] = pd.cut(
        dim_creator["follower_count"],
        bins=[0, 350000, 600000, 10_000_000],
        labels=["Mid-Tier (250K-350K)", "Established (350K-600K)", "Flagship (600K+)"],
    )
    dim_creator.to_csv(STAR_DIR / "dim_creator.csv", index=False)

    # 2. dim_content_type
    ct_unique = sorted(df["content_type"].unique())
    ct_format_map = {
        "Short Highlight Reel": "Short-Form Video",
        "Challenge & Trend Edit": "Short-Form Video",
        "Behind-the-Scenes Vlog": "Long-Form / Mid-Form",
        "Match / Event Breakdown": "Long-Form / Mid-Form",
        "Celebrity / Athlete Interview": "Long-Form / Mid-Form",
        "Podcast / Talk Clip": "Long-Form / Mid-Form",
        "Live Q&A / Fan AMA": "Interactive Live",
        "Static Poster / Carousel": "Static / Carousel",
    }
    dim_content_type = pd.DataFrame({
        "content_type_id": [f"CT{i:02d}" for i in range(1, len(ct_unique) + 1)],
        "content_type_name": ct_unique,
        "format_group": [ct_format_map.get(c, "Other") for c in ct_unique],
    })
    dim_content_type.to_csv(STAR_DIR / "dim_content_type.csv", index=False)
    ct_id_lookup = dict(zip(dim_content_type["content_type_name"], dim_content_type["content_type_id"]))

    # 3. dim_date
    dim_date = (
        df[["post_date", "post_year", "post_quarter", "post_month_num", "post_month_name", "day_of_week_num", "day_name", "is_weekend"]]
        .drop_duplicates(subset=["post_date"])
        .sort_values("post_date")
        .reset_index(drop=True)
    )
    dim_date["date_key"] = dim_date["post_date"].str.replace("-", "", regex=False).astype(int)
    dim_date = dim_date[
        ["date_key", "post_date", "post_year", "post_quarter", "post_month_num", "post_month_name", "day_of_week_num", "day_name", "is_weekend"]
    ]
    dim_date.to_csv(STAR_DIR / "dim_date.csv", index=False)

    # 4. dim_time_slot
    dim_time_slot = pd.DataFrame({
        "hour_key": list(range(24)),
        "hour_label": [f"{h:02d}:00" for h in range(24)],
        "day_part": [assign_day_part(h) for h in range(24)],
        "is_prime_evening": [1 if 18 <= h <= 22 else 0 for h in range(24)],
    })
    dim_time_slot.to_csv(STAR_DIR / "dim_time_slot.csv", index=False)

    # 5. fact_post_engagement (non-corrupted posts; keeps is_deleted & is_zero_view flags for audit KPIs)
    fact_df = df[df["is_corrupted"] == 0].copy()
    fact_df["content_type_id"] = fact_df["content_type"].map(ct_id_lookup)
    fact_df["date_key"] = fact_df["post_date"].str.replace("-", "", regex=False).astype(int)
    fact_df["hour_key"] = fact_df["post_hour"].astype(int)

    fact_cols = [
        "post_id", "creator_id", "content_type_id", "date_key", "hour_key",
        "platform", "title", "duration_sec", "views", "likes", "comments",
        "shares", "saves", "total_interactions", "engagement_rate_pct",
        "post_status", "is_deleted", "is_zero_view", "is_viral_outlier"
    ]
    fact_df[fact_cols].to_csv(STAR_DIR / "fact_post_engagement.csv", index=False)

    # 10-post manual verification output
    audit_df = df[df["post_id"].isin(AUDIT_POST_IDS)].copy()
    audit_df["manual_formula_check"] = np.where(
        (audit_df["is_deleted"] == 0) & (audit_df["views"] > 0),
        np.round(
            ((audit_df["likes"] + audit_df["comments"] + audit_df["shares"] + audit_df["saves"]) / audit_df["views"]) * 100.0,
            4,
        ),
        np.nan,
    )
    audit_df["matches_python"] = np.where(
        audit_df["engagement_rate_pct"].isna() & audit_df["manual_formula_check"].isna(),
        True,
        np.isclose(audit_df["engagement_rate_pct"], audit_df["manual_formula_check"], atol=1e-4),
    )
    audit_cols = [
        "post_id", "platform", "category", "content_type", "post_status",
        "views", "likes", "comments", "shares", "saves",
        "total_interactions", "engagement_rate_pct", "manual_formula_check",
        "is_zero_view", "is_deleted", "is_viral_outlier", "matches_python"
    ]
    audit_df[audit_cols].to_csv(REPORTS_DIR / "10_post_verification.csv", index=False)

    # Aggregate analytical summaries for reporting parity
    valid_df = df[(df["is_deleted"] == 0) & (df["is_corrupted"] == 0) & (df["views"] > 0)].copy()
    typical_df = valid_df[valid_df["is_viral_outlier"] == 0].copy()

    # Content type ranking (by median engagement rate)
    ct_rank = (
        valid_df.groupby("content_type", as_index=False)
        .agg(
            post_count=("post_id", "count"),
            total_views=("views", "sum"),
            median_views=("views", "median"),
            mean_er_pct=("engagement_rate_pct", "mean"),
            median_er_pct=("engagement_rate_pct", "median"),
        )
        .sort_values("median_er_pct", ascending=False)
        .reset_index(drop=True)
    )
    ct_rank["rank_by_median_er"] = ct_rank.index + 1

    # Best posting day & hour (minimum 5 posts per slot to avoid noisy 1-post spikes)
    slot_perf = (
        valid_df.groupby(["day_of_week_num", "day_name", "post_hour"], as_index=False)
        .agg(
            post_count=("post_id", "count"),
            median_er_pct=("engagement_rate_pct", "median"),
            mean_er_pct=("engagement_rate_pct", "mean"),
            median_views=("views", "median"),
        )
    )
    slot_qualified = slot_perf[slot_perf["post_count"] >= 5].sort_values("median_er_pct", ascending=False)
    best_slot = slot_qualified.iloc[0].to_dict()
    worst_slot = slot_qualified.iloc[-1].to_dict()

    day_perf = (
        valid_df.groupby(["day_of_week_num", "day_name"], as_index=False)
        .agg(
            post_count=("post_id", "count"),
            median_er_pct=("engagement_rate_pct", "median"),
            mean_er_pct=("engagement_rate_pct", "mean"),
        )
        .sort_values("median_er_pct", ascending=False)
    )

    hour_perf = (
        valid_df.groupby("post_hour", as_index=False)
        .agg(
            post_count=("post_id", "count"),
            median_er_pct=("engagement_rate_pct", "median"),
            mean_er_pct=("engagement_rate_pct", "mean"),
        )
        .sort_values("median_er_pct", ascending=False)
    )

    dq_metrics = {
        "raw_rows": int(raw_count),
        "duplicates_removed": int(duplicates_removed),
        "deduplicated_rows": int(len(df)),
        "deleted_posts": int((df["is_deleted"] == 1).sum()),
        "corrupted_posts": int((df["is_corrupted"] == 1).sum()),
        "zero_view_posts": int((df["is_zero_view"] == 1).sum()),
        "active_valid_posts": int(len(valid_df)),
        "viral_outlier_posts": int((df["is_viral_outlier"] == 1).sum()),
        "typical_active_posts": int(len(typical_df)),
        "viral_views_threshold": round(float(viral_threshold), 2),
        "q1_views": round(q1_views, 2),
        "q3_views": round(q3_views, 2),
        "iqr_views": round(iqr_views, 2),
        "p99_views": round(p99_views, 2),
        "overall_median_er_pct": round(float(valid_df["engagement_rate_pct"].median()), 4),
        "overall_mean_er_pct": round(float(valid_df["engagement_rate_pct"].mean()), 4),
        "typical_mean_er_pct": round(float(typical_df["engagement_rate_pct"].mean()), 4),
        "viral_mean_er_pct": round(float(valid_df.loc[valid_df["is_viral_outlier"] == 1, "engagement_rate_pct"].mean()), 4),
        "weighted_er_pct": round(float((valid_df["total_interactions"].sum() / valid_df["views"].sum()) * 100.0), 4),
        "total_active_views": int(valid_df["views"].sum()),
        "total_active_interactions": int(valid_df["total_interactions"].sum()),
        "best_day": str(day_perf.iloc[0]["day_name"]),
        "best_day_median_er_pct": round(float(day_perf.iloc[0]["median_er_pct"]), 4),
        "best_hour": int(hour_perf.iloc[0]["post_hour"]),
        "best_hour_median_er_pct": round(float(hour_perf.iloc[0]["median_er_pct"]), 4),
        "best_day_hour_slot": {
            "day_name": str(best_slot["day_name"]),
            "post_hour": int(best_slot["post_hour"]),
            "post_count": int(best_slot["post_count"]),
            "median_er_pct": round(float(best_slot["median_er_pct"]), 4),
        },
        "worst_day_hour_slot": {
            "day_name": str(worst_slot["day_name"]),
            "post_hour": int(worst_slot["post_hour"]),
            "post_count": int(worst_slot["post_count"]),
            "median_er_pct": round(float(worst_slot["median_er_pct"]), 4),
        },
        "top_content_types": ct_rank.round(4).to_dict(orient="records"),
    }

    with open(REPORTS_DIR / "data_quality_metrics.json", "w", encoding="utf-8") as f:
        json.dump(dq_metrics, f, indent=2)

    print("Cleaning complete:")
    print(f"  Raw rows:            {dq_metrics['raw_rows']}")
    print(f"  Duplicates removed:  {dq_metrics['duplicates_removed']}")
    print(f"  Deleted posts:       {dq_metrics['deleted_posts']}")
    print(f"  Corrupted posts:     {dq_metrics['corrupted_posts']}")
    print(f"  Zero-view posts:     {dq_metrics['zero_view_posts']}")
    print(f"  Active valid posts:  {dq_metrics['active_valid_posts']}")
    print(f"  Viral outliers:      {dq_metrics['viral_outlier_posts']} (views >= {dq_metrics['viral_views_threshold']:,.0f})")
    print(f"  Best day & hour:     {dq_metrics['best_day_hour_slot']['day_name']} at {dq_metrics['best_day_hour_slot']['post_hour']:02d}:00 ({dq_metrics['best_day_hour_slot']['median_er_pct']:.2f}% median ER)")
    print(f"  Top content type:    {ct_rank.iloc[0]['content_type']} ({ct_rank.iloc[0]['median_er_pct']:.2f}% median ER)")


if __name__ == "__main__":
    main()
