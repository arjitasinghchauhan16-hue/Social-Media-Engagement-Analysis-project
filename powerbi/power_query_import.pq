// Power Query (M) template for loading Star Schema CSVs into Power BI Desktop
// Update ProjectRoot parameter if you move the repository folder.

let
    ProjectRoot = "C:\Users\Arjita singh chauhan\.gemini\antigravity\scratch\social_media_engagement_analysis\data\star_schema\",

    LoadFact = let
        Source = Csv.Document(File.Contents(ProjectRoot & "fact_post_engagement.csv"), [Delimiter=",", Columns=19, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
        Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
        Typed = Table.TransformColumnTypes(Promoted, {
            {"post_id", type text},
            {"creator_id", type text},
            {"content_type_id", type text},
            {"date_key", Int64.Type},
            {"hour_key", Int64.Type},
            {"platform", type text},
            {"title", type text},
            {"duration_sec", Int64.Type},
            {"views", Int64.Type},
            {"likes", Int64.Type},
            {"comments", Int64.Type},
            {"shares", Int64.Type},
            {"saves", Int64.Type},
            {"total_interactions", Int64.Type},
            {"engagement_rate_pct", type number},
            {"post_status", type text},
            {"is_deleted", Int64.Type},
            {"is_zero_view", Int64.Type},
            {"is_viral_outlier", Int64.Type}
        })
    in
        Typed
in
    LoadFact
