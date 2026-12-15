# 10-Post Engagement Rate Formula Verification

To confirm calculation parity across **manual math**, **Python (`scripts/clean_posts.py`)**, and **Oracle SQL (`03_engagement_queries.sql` / `vw_10_post_audit`)**, 10 representative posts were audited—including typical uploads, a high-engagement live Q&A, a viral outlier, a zero-view post, and a deleted post.

**Formula:**

$$\text{Engagement Rate (\%)} = \frac{\text{Likes} + \text{Comments} + \text{Shares} + \text{Saves}}{\text{NULLIF}(\text{Views}, 0)} \times 100$$

| Post ID | Platform | Content Type | Status | Views | Likes | Comments | Shares | Saves | Total Interactions | Manual Calc (%) | Python (%) | SQL (%) | Edge-Case Flag |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `POST-00005` | YouTube | Short Highlight Reel | published | 48,000 | 2,100 | 185 | 340 | 255 | 2,880 | 6.0000 | 6.0000 | 6.0000 | Typical |
| `POST-00010` | YouTube | Behind-the-Scenes Vlog | published | 36,500 | 1,980 | 240 | 195 | 310 | 2,725 | 7.4658 | 7.4658 | 7.4658 | Typical |
| `POST-00015` | YouTube | Live Q&A / Fan AMA | published | 20,000 | 1,280 | 310 | 140 | 170 | 1,900 | 9.5000 | 9.5000 | 9.5000 | High-ER Live Q&A |
| `POST-00019` | YouTube | Live Q&A / Fan AMA | published | 0 | 0 | 0 | 0 | 0 | 0 | NULL | NULL | NULL | `is_zero_view = 1` |
| `POST-00021` | Instagram | Static Poster / Carousel | published | 15,000 | 310 | 24 | 42 | 74 | 450 | 3.0000 | 3.0000 | 3.0000 | Low-ER Static |
| `POST-00026` | YouTube | Short Highlight Reel | published | 2,450,000 | 184,000 | 14,200 | 42,500 | 29,800 | 270,500 | 11.0408 | 11.0408 | 11.0408 | `is_viral_outlier = 1` |
| `POST-00031` | YouTube | Celebrity / Athlete Interview | published | 50,000 | 2,250 | 190 | 310 | 250 | 3,000 | 6.0000 | 6.0000 | 6.0000 | Typical |
| `POST-00043` | TikTok | Live Q&A / Fan AMA | deleted | NULL | NULL | 254 | 542 | 484 | NULL | NULL | NULL | NULL | `is_deleted = 1` |
| `POST-00051` | TikTok | Challenge & Trend Edit | published | 64,000 | 3,520 | 280 | 620 | 700 | 5,120 | 8.0000 | 8.0000 | 8.0000 | Typical |
| `POST-00061` | YouTube | Match / Event Breakdown | published | 42,500 | 1,530 | 215 | 190 | 190 | 2,125 | 5.0000 | 5.0000 | 5.0000 | Typical |

## Verification Result
- All **10/10 posts** match to 4 decimal places across manual calculation, Python (`reports/10_post_verification.csv`), and SQL (`vw_10_post_audit`).
- `POST-00019` (zero views) and `POST-00043` (deleted) return `NULL` safely instead of raising divide-by-zero errors or inserting misleading `0.00%` values.
