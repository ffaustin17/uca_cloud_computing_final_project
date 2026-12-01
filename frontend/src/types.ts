export interface User {
  id: string;
  username: string;
  timezone: string;
}
export interface Job {
  id: string;
  name: string;
  position: string;
  start_date: string | null;
  description: string;
  archived: boolean;
}
export interface Entry {
  id: string;
  job_id: string;
  started_at: string;
  ended_at: string;
  notes: string;
}
export interface Task {
  id: string;
  job_id: string | null;
  status: string;
  attempts: number;
  error: string | null;
  filename: string | null;
  row_count: number | null;
  checksum: string | null;
}
export interface ExportRequest {
  id: string;
  created_at: string;
  output_mode: string;
  start_date: string;
  end_date: string;
  jobs: Pick<Job, "id" | "name">[];
  status: string;
  completed: number;
  total: number;
  tasks: Task[];
}
