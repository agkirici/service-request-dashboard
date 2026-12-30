import { FormEvent } from "react";
import { PRIORITIES } from "../api";

export default function RequestForm({ onAdd }: { onAdd: (values: object) => Promise<boolean> }) {
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    if (await onAdd(Object.fromEntries(new FormData(form)))) form.reset();
  };

  return (
    <form onSubmit={submit} className="card grid gap-3 sm:grid-cols-[1fr_10rem_8rem_auto]">
      <input name="title" aria-label="Title" placeholder="What is wrong?" required maxLength={120} className="field" />
      <input name="team" aria-label="Team" placeholder="Team" required maxLength={40} className="field" />
      <select name="priority" aria-label="Priority" defaultValue="Medium" className="field">
        {PRIORITIES.map((p) => <option key={p}>{p}</option>)}
      </select>
      <button className="button">Add</button>
    </form>
  );
}
