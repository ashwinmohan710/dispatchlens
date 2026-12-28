# Power BI report

The report reads three SQL views defined in `sql/schema.sql`.

1. Start the stack with `docker compose up` and let it collect a few minutes of data.
2. In Power BI Desktop, add the queries in `queries.pq`.
3. Add the measures in `measures.dax`.
4. Build the page: cards for Records Checked and Pass Rate, a line chart of `pass_rate` by
   `minute` and `source`, and a bar chart of Issue Count by `kind`.

Without a database connection, the same data is available as CSV from
`/api/export/quality_by_source.csv`, `quality_by_minute.csv` and `issue_summary.csv`.
