// Power Query (M). Create one blank query per block and paste it into the Advanced Editor.

// QualityBySource
let Source = PostgreSQL.Database("localhost:5432", "lens"),
    Data = Source{[Schema="public", Item="quality_by_source"]}[Data]
in Data

// QualityByMinute
let Source = PostgreSQL.Database("localhost:5432", "lens"),
    Data = Source{[Schema="public", Item="quality_by_minute"]}[Data]
in Data

// IssueSummary
let Source = PostgreSQL.Database("localhost:5432", "lens"),
    Data = Source{[Schema="public", Item="issue_summary"]}[Data]
in Data
