export const STATUSES = ["Open", "In progress", "Resolved"] as const;
export const PRIORITIES = ["Low", "Medium", "High"] as const;
export type Status = (typeof STATUSES)[number];
export type Priority = (typeof PRIORITIES)[number];

export interface ServiceRequest {
  id: number;
  title: string;
  team: string;
  priority: Priority;
  status: Status;
  due: string;
  overdue: boolean;
}

export interface TeamRow {
  team: string;
  total: number;
  unresolved: number;
  overdue: number;
  days_to_resolve: number | null;
}

export interface Change {
  old_status: Status;
  new_status: Status;
  changed: string;
}

export async function get<T>(url: string): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) throw new Error("Could not reach the API. Is it running?");
  return response.json();
}

export async function send(url: string, method: "POST" | "PATCH", body: object) {
  const response = await fetch(url, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) throw new Error((await response.json()).error);
}
