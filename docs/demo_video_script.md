# Demo Video Walkthrough Script (2.5 Minutes)

Keep the screen recording natural and steady—walk through the actual code, SQL views, and dashboard rather than reading slides.

## Shot List & Talking Points

### 1. Intro & Problem Setup (0:00 – 0:25)
- **On screen:** `README.md` and `docs/star_schema_diagram.png`.
- **Say:** "Hi, I'm Arjita. This is my Social Media Engagement Analysis project focused on Sports and Entertainment creators across YouTube, Instagram, and TikTok. I wanted to find which content formats and posting windows actually drive engagement, while cleaning real-world issues like duplicate IDs, deleted uploads, zero-view drafts, and viral outliers."

### 2. Python Cleaning & Edge-Case Handling (0:25 – 0:55)
- **On screen:** `scripts/clean_posts.py` and terminal output from running it.
- **Say:** "Starting with 1,200 raw rows, `clean_posts.py` removes 15 duplicate post IDs, standardizes mixed timestamps and platform labels, and quarantines 18 deleted posts plus 3 corrupted metric rows. For the 14 zero-view posts, I kept them flagged in the table but set engagement rate to NULL so they never divide by zero or pull down averages. I also flagged 10 viral posts with 500K+ views so we can compare typical performance against breakout spikes."

### 3. Oracle SQL & 10-Post Formula Check (0:55 – 1:30)
- **On screen:** `sql/oracle/01_ddl_star_schema.sql`, `03_engagement_queries.sql`, and `docs/engagement_verification_10_posts.md`.
- **Say:** "In Oracle SQL, I modeled a 5-table star schema—`fact_post_engagement` linked to creator, content type, date, and hourly time-slot dimensions. Using `NULLIF(views, 0)` and `MEDIAN` / `RANK()` window functions, I verified the engagement rate formula on 10 sample posts—covering normal uploads, a live Q&A, a viral hit, a zero-view post, and a deleted post—confirming exact parity across manual math, Python, and SQL."

### 4. Interactive Dashboard Walkthrough (1:30 – 2:10)
- **On screen:** `dashboard/index.html` (or `Sports_Entertainment_Engagement.pbix` in Power BI Desktop).
- **Show:** Toggle the Platform slicer (`YouTube` -> `All`), toggle `Exclude Viral Outliers`, hover over the Day × Hour heatmap (`Saturday 21:00`), and click a Format Group to drill down into individual content types.
- **Say:** "In the dashboard, slicers let you filter by platform, niche, content type, or toggle viral outliers off. Live Q&A / Fan AMA leads all formats at 9.76% median engagement, while Short Highlight Reels drive the most total views at nearly 33 million. On the timing heatmap, Saturday at 9 PM stands out at 10.11% median engagement."

### 5. Wrap-up (2:10 – 2:30)
- **On screen:** `docs/insights_summary.md` and `reports/figures/viral_outliers_vs_typical.png`.
- **Say:** "The main takeaway is pairing high-reach short highlights with interactive Q&As and behind-the-scenes vlogs during Friday and Saturday evening windows. Everything—code, Oracle SQL scripts, star-schema CSVs, and documentation—is in the GitHub repository. Thanks for watching."
