import { useState } from "react";
import { Change, get, Priority, ServiceRequest, Status, STATUSES } from "../api";

const badge: Record<Priority, string> = {
  Low: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
  Medium: "bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300",
  High: "bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300",
};

interface Props {
  request: ServiceRequest;
  onStatus: (status: Status) => Promise<boolean>;
}

export default function RequestItem({ request: r, onStatus }: Props) {
  const [changes, setChanges] = useState<Change[] | null>(null);
  const load = async () => setChanges(await get<Change[]>(`/api/requests/${r.id}/history`).catch(() => []));

  return (
    <li className={`card ${r.overdue ? "border-l-4 border-l-rose-500" : ""}`}>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <div className="flex-1">
          <p className="font-medium">{r.title}</p>
          <p className="text-sm text-slate-500">{r.team} · due {r.due}{r.overdue && " · overdue"}</p>
        </div>
        <span className={`self-start rounded-full px-2.5 py-1 text-xs font-medium sm:self-center ${badge[r.priority]}`}>
          {r.priority}
        </span>
        <button type="button" aria-expanded={changes !== null} className="text-sm text-indigo-500 hover:underline"
          onClick={() => (changes ? setChanges(null) : void load())}>
          History
        </button>
        <select aria-label={`Status of ${r.title}`} value={r.status} className="field"
          onChange={async (e) => {
            if ((await onStatus(e.target.value as Status)) && changes) await load();
          }}>
          {STATUSES.map((s) => <option key={s}>{s}</option>)}
        </select>
      </div>
      {changes && (
        <ol className="mt-3 space-y-1 border-t border-slate-200 pt-3 text-sm text-slate-500 dark:border-slate-800">
          {changes.map((c, i) => <li key={i}>{c.changed}: {c.old_status} → {c.new_status}</li>)}
          {!changes.length && <li>No changes yet.</li>}
        </ol>
      )}
    </li>
  );
}
