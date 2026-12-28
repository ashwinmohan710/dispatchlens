export interface Source {
  name: string;
  title: string;
  status: "healthy" | "failing" | "stale" | "waiting";
  records: number;
  pass_rate: number | null;
  recent_pass_rate: number | null;
  age_seconds: number | null;
  freshness_seconds: number;
  downstream: string[];
  fault: string | null;
}
export interface TrendPoint { source: string; bucket: string; pass_rate: number }
export interface IssueRow { source: string; kind: string; field: string; occurrences: number; last_seen: string }
export interface Overview { sources: Source[]; trend: TrendPoint[]; issues: IssueRow[]; simulating: boolean }
export interface Rejected {
  id: number;
  source: string;
  received_at: string;
  payload: Record<string, unknown>;
  issues: { kind: string; field: string; detail: string }[];
}

export const KINDS: Record<string, string> = {
  schema_drift: "Schema drift",
  missing_field: "Missing field",
  stale_record: "Stale record",
  invalid_value: "Invalid value",
  silent_feed: "Silent feed",
};
export const COLORS: Record<string, string> = {
  booking: "#2447d8",
  warehouse_scan: "#0f8a6a",
  flight_manifest: "#d9822b",
};
export const clock = (iso: string) => new Date(iso).toLocaleTimeString([], { hour12: false });
