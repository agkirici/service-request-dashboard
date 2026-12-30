import { useCallback, useEffect, useState } from "react";
import { get, send, ServiceRequest, STATUSES, TeamRow } from "./api";
import RequestForm from "./components/RequestForm";
import RequestItem from "./components/RequestItem";
import TeamReport from "./components/TeamReport";

// Overdue first, then open work by due date, resolved last.
const rank = (r: ServiceRequest) => (r.overdue ? 0 : r.status === "Resolved" ? 2 : 1);
const byUrgency = (a: ServiceRequest, b: ServiceRequest) => rank(a) - rank(b) || a.due.localeCompare(b.due);

export default function App() {
  const [requests, setRequests] = useState<ServiceRequest[] | null>(null);
  const [report, setReport] = useState<TeamRow[]>([]);
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const [list, teams] = await Promise.all([
        get<ServiceRequest[]>("/api/requests"),
        get<TeamRow[]>("/api/report"),
      ]);
      setRequests(list);
      setReport(teams);
    } catch (problem) {
      setError((problem as Error).message);
    }
  }, []);

  useEffect(() => void load(), [load]);

  const save = async (url: string, method: "POST" | "PATCH", body: object) => {
    try {
      await send(url, method, body);
      setError("");
      await load();
      return true;
    } catch (problem) {
      setError((problem as Error).message);
      return false;
    }
  };

  const all = requests ?? [];
  const shown = all
    .filter((r) => (!status || r.status === status) && r.title.toLowerCase().includes(search.toLowerCase()))
    .sort(byUrgency);
  const totals = [
    ["Open", all.filter((r) => r.status === "Open").length],
    ["In progress", all.filter((r) => r.status === "In progress").length],
    ["Overdue", all.filter((r) => r.overdue).length],
  ] as const;

  return (
    <main className="mx-auto max-w-4xl space-y-6 p-4 sm:p-8">
      <h1 className="text-2xl font-semibold tracking-tight">Service requests</h1>

      <section className="grid grid-cols-3 gap-3">
        {totals.map(([label, count]) => (
          <div key={label} className="card">
            <p className="text-sm text-slate-500">{label}</p>
            <p className={`text-3xl font-semibold ${label === "Overdue" && count ? "text-rose-600" : ""}`}>{count}</p>
          </div>
        ))}
      </section>

      <RequestForm onAdd={(values) => save("/api/requests", "POST", values)} />

      {error && <p role="alert" className="rounded-lg bg-rose-100 p-3 text-sm text-rose-800">{error}</p>}

      <TeamReport rows={report} />

      <div className="flex flex-col gap-3 sm:flex-row">
        <input aria-label="Search" placeholder="Search titles" value={search}
          onChange={(e) => setSearch(e.target.value)} className="field flex-1" />
        <select aria-label="Filter by status" value={status} onChange={(e) => setStatus(e.target.value)} className="field">
          <option value="">All statuses</option>
          {STATUSES.map((s) => <option key={s}>{s}</option>)}
        </select>
      </div>

      <ul className="space-y-2">
        {shown.map((r) => (
          <RequestItem key={r.id} request={r}
            onStatus={(next) => save(`/api/requests/${r.id}`, "PATCH", { status: next })} />
        ))}
        {!shown.length && (
          <li className="card text-sm text-slate-500">{requests ? "No requests match." : "Loading…"}</li>
        )}
      </ul>
    </main>
  );
}
