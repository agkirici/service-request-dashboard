import { TeamRow } from "../api";

export default function TeamReport({ rows }: { rows: TeamRow[] }) {
  const most = Math.max(1, ...rows.map((r) => r.unresolved));
  return (
    <section className="card overflow-x-auto">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h2 className="font-semibold">By team</h2>
        <a href="/api/requests.csv" download="requests.csv" className="text-sm text-indigo-500 hover:underline">
          Export CSV
        </a>
      </div>
      <table className="w-full text-left text-sm">
        <thead className="text-slate-500">
          <tr><th className="py-1 font-medium">Team</th><th className="w-1/3 font-medium">Unresolved</th>
            <th className="font-medium">Overdue</th><th className="font-medium">Days to resolve</th></tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.team} className="border-t border-slate-200 dark:border-slate-800">
              <td className="py-2">{r.team}</td>
              <td>
                <div className="flex items-center gap-2">
                  <div className="h-2 rounded-full bg-indigo-500" style={{ width: `${(r.unresolved / most) * 70}%` }} />
                  {r.unresolved}
                </div>
              </td>
              <td className={r.overdue ? "font-medium text-rose-500" : ""}>{r.overdue}</td>
              <td>{r.days_to_resolve ?? "–"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
