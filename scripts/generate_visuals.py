"""Generate publication-style matplotlib charts and the star-schema diagram.

Usage:
    python scripts/generate_visuals.py
"""
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
CLEANED_CSV = ROOT / "data" / "cleaned" / "posts_cleaned.csv"
FIG_DIR = ROOT / "reports" / "figures"
DOCS_DIR = ROOT / "docs"

# Editorial plum / rose / sage palette
PLUM = "#6B2D5C"
ROSE = "#C85A82"
CORAL = "#E88D72"
SAGE = "#4A8B8C"
GOLD = "#D4A359"
BG_CANVAS = "#FFFDF9"
BG_CARD = "#FAF3F6"
TEXT_DARK = "#2B2129"
TEXT_MUTED = "#6D5B67"
GRID_COLOR = "#EEDFE6"

plt.rcParams.update({
    "figure.facecolor": BG_CANVAS,
    "axes.facecolor": BG_CANVAS,
    "axes.edgecolor": GRID_COLOR,
    "axes.labelcolor": TEXT_DARK,
    "xtick.color": TEXT_DARK,
    "ytick.color": TEXT_DARK,
    "text.color": TEXT_DARK,
    "font.family": "DejaVu Sans",
})


def build_star_schema_diagram() -> None:
    fig, ax = plt.subplots(figsize=(13, 8), dpi=200)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    fig.patch.set_facecolor(BG_CANVAS)

    ax.text(
        50, 95.5,
        "Star Schema Architecture — Sports & Entertainment Social Media Analytics",
        ha="center", va="center", fontsize=14, fontweight="bold", color=PLUM
    )
    ax.text(
        50, 91.5,
        "Grain: 1 row per social media post (fact_post_engagement joined to 4 conformed dimensions)",
        ha="center", va="center", fontsize=9.5, color=TEXT_MUTED
    )

    def draw_table(x, y, w, h, title, header_color, fields):
        box = mpatches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.3,rounding_size=1.2",
            linewidth=1.5, edgecolor=header_color, facecolor="#FFFFFF"
        )
        ax.add_patch(box)
        header = mpatches.FancyBboxPatch(
            (x, y + h - 5.2), w, 5.2,
            boxstyle="round,pad=0.3,rounding_size=1.0",
            linewidth=0, facecolor=header_color
        )
        ax.add_patch(header)
        ax.text(x + w / 2, y + h - 2.6, title, ha="center", va="center",
                fontsize=10, fontweight="bold", color="#FFFFFF")
        line_y = y + h - 8.2
        step = (h - 7.5) / max(len(fields), 1)
        for field_name, tag in fields:
            weight = "bold" if "PK" in tag else "normal"
            col = PLUM if "PK" in tag else (ROSE if "FK" in tag else TEXT_DARK)
            ax.text(x + 1.4, line_y, field_name, ha="left", va="center", fontsize=8.3, fontweight=weight, color=col)
            if tag:
                ax.text(x + w - 1.4, line_y, tag, ha="right", va="center", fontsize=7.5, fontweight="bold", color=col)
            line_y -= step

    # Center Fact Table
    draw_table(
        34, 24, 32, 48,
        "fact_post_engagement", PLUM,
        [
            ("post_id", "PK"),
            ("creator_id", "FK"),
            ("content_type_id", "FK"),
            ("date_key", "FK"),
            ("hour_key", "FK"),
            ("platform", "VARCHAR2"),
            ("title / duration_sec", "ATTR"),
            ("views, likes, comments", "METRIC"),
            ("shares, saves", "METRIC"),
            ("total_interactions", "METRIC"),
            ("engagement_rate_pct", "KPI %"),
            ("post_status", "ATTR"),
            ("is_deleted, is_zero_view", "FLAG"),
            ("is_viral_outlier", "FLAG"),
        ],
    )

    # Top-Left: dim_creator
    draw_table(
        3, 57, 25, 27,
        "dim_creator", ROSE,
        [
            ("creator_id", "PK"),
            ("creator_name", "ATTR"),
            ("category", "ATTR"),
            ("country", "ATTR"),
            ("follower_count", "NUM"),
            ("follower_tier", "ATTR"),
        ],
    )

    # Bottom-Left: dim_content_type
    draw_table(
        3, 14, 25, 24,
        "dim_content_type", SAGE,
        [
            ("content_type_id", "PK"),
            ("content_type_name", "ATTR"),
            ("format_group", "ATTR"),
        ],
    )

    # Top-Right: dim_date
    draw_table(
        72, 53, 25, 31,
        "dim_date", ROSE,
        [
            ("date_key", "PK"),
            ("post_date", "DATE"),
            ("post_year, post_quarter", "HIER"),
            ("post_month_num, name", "HIER"),
            ("day_of_week_num", "SORT"),
            ("day_name, is_weekend", "ATTR"),
        ],
    )

    # Bottom-Right: dim_time_slot
    draw_table(
        72, 14, 25, 25,
        "dim_time_slot", SAGE,
        [
            ("hour_key (0-23)", "PK"),
            ("hour_label (HH:00)", "ATTR"),
            ("day_part", "HIER"),
            ("is_prime_evening", "FLAG"),
        ],
    )

    # Relationship connectors (1 : N)
    conn_kw = dict(arrowstyle="-|>", lw=1.6, color=TEXT_MUTED, shrinkA=2, shrinkB=2)
    ax.annotate("", xy=(34, 62), xytext=(28, 70), arrowprops=conn_kw)
    ax.text(30.5, 68.5, "1 : N", fontsize=8, color=PLUM, fontweight="bold")

    ax.annotate("", xy=(34, 42), xytext=(28, 28), arrowprops=conn_kw)
    ax.text(30.0, 31.5, "1 : N", fontsize=8, color=PLUM, fontweight="bold")

    ax.annotate("", xy=(66, 58), xytext=(72, 68), arrowprops=conn_kw)
    ax.text(67.2, 65.5, "1 : N", fontsize=8, color=PLUM, fontweight="bold")

    ax.annotate("", xy=(66, 38), xytext=(72, 27), arrowprops=conn_kw)
    ax.text(68.2, 34.5, "1 : N", fontsize=8, color=PLUM, fontweight="bold")

    ax.text(
        50, 4.5,
        "Engagement Rate (%) = ((likes + comments + shares + saves) / NULLIF(views, 0)) * 100   |   Deleted & corrupted rows filtered in analytical views",
        ha="center", va="center", fontsize=8.5, color=TEXT_MUTED
    )

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(DOCS_DIR / "star_schema_diagram.png", bbox_inches="tight", dpi=200)
    plt.close(fig)


def build_charts() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(CLEANED_CSV)
    active = df[(df["is_deleted"] == 0) & (df["views"] > 0)].copy()

    # 1. Content Type Ranking (Median vs Mean ER)
    ct = (
        active.groupby("content_type", as_index=False)
        .agg(
            post_count=("post_id", "count"),
            median_er=("engagement_rate_pct", "median"),
            mean_er=("engagement_rate_pct", "mean"),
        )
        .sort_values("median_er", ascending=True)
    )
    fig, ax = plt.subplots(figsize=(10.5, 5.8), dpi=180)
    colors = [ROSE if i >= len(ct) - 3 else "#D9B8C7" for i in range(len(ct))]
    colors[-1] = PLUM
    bars = ax.barh(ct["content_type"], ct["median_er"], color=colors, height=0.62, edgecolor="none", label="Median Engagement Rate (%)")
    ax.scatter(ct["mean_er"], ct["content_type"], color=GOLD, s=65, zorder=4, edgecolor=TEXT_DARK, linewidth=0.7, label="Mean Engagement Rate (%)")

    for bar, (_, row) in zip(bars, ct.iterrows()):
        x_text = max(row["median_er"], row["mean_er"]) + 0.25
        ax.text(
            x_text,
            bar.get_y() + bar.get_height() / 2,
            f"{row['median_er']:.2f}%  (n={int(row['post_count'])})",
            va="center", ha="left", fontsize=9, color=TEXT_DARK
        )

    ax.set_xlim(0, ct["median_er"].max() + 2.3)
    ax.set_xlabel("Engagement Rate (%)")
    ax.set_title("Content Types Ranked by Median Engagement Rate (Active Posts, n = 1,150)", fontsize=12.5, fontweight="bold", color=PLUM, pad=12)
    ax.grid(axis="x", color=GRID_COLOR, linestyle="--", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor=GRID_COLOR)
    fig.savefig(FIG_DIR / "engagement_by_content_type.png", bbox_inches="tight", dpi=180)
    plt.close(fig)

    # 2. Posting Day x Hour Heatmap
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    pivot = (
        active.groupby(["day_name", "post_hour"])["engagement_rate_pct"]
        .median()
        .unstack(fill_value=np.nan)
        .reindex(day_order)
    )
    fig, ax = plt.subplots(figsize=(13.5, 5.0), dpi=180)
    cmap = sns.blend_palette(["#FAF0F4", "#E6B8CC", ROSE, PLUM], as_cmap=True)
    sns.heatmap(
        pivot, cmap=cmap, annot=True, fmt=".1f", annot_kws={"size": 7.5},
        linewidths=0.6, linecolor="#FFFFFF",
        cbar_kws={"label": "Median Engagement Rate (%)"}, ax=ax
    )
    ax.set_title("Posting Timing Heatmap: Median Engagement Rate (%) by Day & Hour", fontsize=12.5, fontweight="bold", color=PLUM, pad=12)
    ax.set_xlabel("Hour of Day (00:00 - 23:00)")
    ax.set_ylabel("")
    ax.set_xticklabels([f"{h:02d}" for h in pivot.columns], rotation=0)
    fig.savefig(FIG_DIR / "posting_day_hour_heatmap.png", bbox_inches="tight", dpi=180)
    plt.close(fig)

    # 3. Viral Outliers vs Typical Posts
    seg = (
        active.groupby("is_viral_outlier", as_index=False)
        .agg(
            posts=("post_id", "count"),
            total_views=("views", "sum"),
            median_er=("engagement_rate_pct", "median"),
            mean_er=("engagement_rate_pct", "mean"),
        )
    )
    seg["label"] = seg["is_viral_outlier"].map({0: "Typical Posts\n(views < 500K)", 1: "Viral Outliers\n(views >= 500K)"})
    seg["post_share"] = seg["posts"] / seg["posts"].sum() * 100
    seg["view_share"] = seg["total_views"] / seg["total_views"].sum() * 100

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=180)

    x = np.arange(len(seg))
    w = 0.34
    b1 = ax1.bar(x - w / 2, seg["post_share"], width=w, color=SAGE, label="% of Active Posts")
    b2 = ax1.bar(x + w / 2, seg["view_share"], width=w, color=ROSE, label="% of Total Views")
    for b in list(b1) + list(b2):
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5, f"{b.get_height():.1f}%", ha="center", fontsize=9)
    ax1.set_xticks(x)
    ax1.set_xticklabels(seg["label"])
    ax1.set_ylim(0, 112)
    ax1.set_ylabel("Share (%)")
    ax1.set_title("Volume Skew: 10 Viral Posts Drive Outsized Views", fontsize=11, fontweight="bold", color=PLUM)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(frameon=True, facecolor="#FFFFFF", edgecolor=GRID_COLOR)

    b3 = ax2.bar(x - w / 2, seg["median_er"], width=w, color=PLUM, label="Median ER (%)")
    b4 = ax2.bar(x + w / 2, seg["mean_er"], width=w, color=GOLD, label="Mean ER (%)")
    for b in list(b3) + list(b4):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.3, f"{b.get_height():.2f}%", ha="center", fontsize=9)
    ax2.set_xticks(x)
    ax2.set_xticklabels(seg["label"])
    ax2.set_ylim(0, 16)
    ax2.set_ylabel("Engagement Rate (%)")
    ax2.set_title("Engagement Rate: Typical vs Viral Outliers", fontsize=11, fontweight="bold", color=PLUM)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(frameon=True, facecolor="#FFFFFF", edgecolor=GRID_COLOR)

    fig.tight_layout(pad=2.0)
    fig.savefig(FIG_DIR / "viral_outliers_vs_typical.png", bbox_inches="tight", dpi=180)
    plt.close(fig)

    # 4. Category & Platform Performance
    cat_perf = (
        active.groupby(["category", "platform"], as_index=False)
        .agg(median_er=("engagement_rate_pct", "median"), total_views=("views", "sum"))
        .sort_values("median_er", ascending=True)
    )
    plat_palette = {"YouTube": PLUM, "Instagram": ROSE, "TikTok": SAGE}
    fig, ax = plt.subplots(figsize=(10.5, 5.2), dpi=180)
    bar_colors = [plat_palette[p] for p in cat_perf["platform"]]
    bars = ax.barh(cat_perf["category"], cat_perf["median_er"], color=bar_colors, height=0.6)
    for bar, (_, row) in zip(bars, cat_perf.iterrows()):
        ax.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height() / 2,
                f"{row['median_er']:.2f}% ({row['platform']})", va="center", fontsize=8.8)
    ax.set_xlim(0, cat_perf["median_er"].max() + 2.2)
    ax.set_xlabel("Median Engagement Rate (%)")
    ax.set_title("Sports & Entertainment Niches by Median Engagement Rate & Primary Platform", fontsize=12, fontweight="bold", color=PLUM, pad=12)
    ax.grid(axis="x", color=GRID_COLOR, linestyle="--", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    legend_handles = [mpatches.Patch(color=c, label=p) for p, c in plat_palette.items()]
    ax.legend(handles=legend_handles, loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor=GRID_COLOR)
    fig.savefig(FIG_DIR / "platform_category_summary.png", bbox_inches="tight", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    build_star_schema_diagram()
    build_charts()
    print("Generated star_schema_diagram.png and 4 analytical figures.")
