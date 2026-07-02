export type Role = "admin" | "operator" | "viewer";

export interface Me {
  id: number;
  email: string;
  role: Role;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export type JobStatus =
  | "queued"
  | "running"
  | "paused"
  | "done"
  | "failed"
  | "cancelled";

export interface Job {
  id: number;
  keyword: string;
  location: string;
  language: string;
  country: string;
  max_results: number;
  proxy: string | null;
  concurrency: number;
  timeout: number;
  status: JobStatus;
  scrapyd_job_id: string | null;
  items_scraped: number;
  items_new: number;
  error: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  duration_seconds: number | null;
  created_by: number | null;
}

export interface Company {
  id: number;
  name: string;
  category: string | null;
  website: string | null;
  emails: string[];
  phones: string[];
  address: string | null;
  city: string | null;
  country: string | null;
  latitude: number | null;
  longitude: number | null;
  rating: number | null;
  reviews: number | null;
  source: string;
  keyword: string | null;
  first_seen: string;
  last_seen: string;
}

export interface CompanyDetail extends Company {
  place_id: string | null;
  gmaps_url: string | null;
  opening_hours: Record<string, string> | null;
  raw: Record<string, unknown> | null;
}

export interface Settings {
  concurrency: number;
  timeout: number;
  retries: number;
  proxy_url: string;
  proxy_rotation: boolean;
  google_delay: number;
  playwright_headless: boolean;
  user_agent: string;
  workers: number;
  export_format: string;
}

export interface User {
  id: number;
  email: string;
  role: Role;
  is_active: boolean;
  created_at: string;
  last_login: string | null;
}

export interface LogEntry {
  id: number;
  level: "debug" | "info" | "warning" | "error";
  source: string;
  message: string;
  job_id: number | null;
  created_at: string;
}

export interface Stats {
  cards: {
    total_companies: number;
    today_scrapes: number;
    running_jobs: number;
    failed_jobs: number;
    success_rate: number;
    proxy_status: string;
  };
  companies_per_day: { date: string; value: number }[];
  jobs_per_day: { date: string; value: number }[];
  success_rate_per_day: { date: string; value: number }[];
  response_time_per_day: { date: string; value: number }[];
  jobs_daily: number;
  jobs_weekly: number;
  jobs_monthly: number;
  avg_duration_seconds: number;
  proxy_usage: number;
  top_keywords: { keyword: string; count: number }[];
}
