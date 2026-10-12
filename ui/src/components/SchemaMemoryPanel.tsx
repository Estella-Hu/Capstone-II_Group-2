"use client";

import { useEffect, useState } from "react";
import { request } from "@/lib/api/base";
import type { SchemaMemoryUse } from "@/lib/types";

type Entry = { memory_id: string; session_id: string; intent_summary: string };

export function SchemaMemoryPanel({ domain, chatId, executed, streaming, enabled, used }: {
  domain: string | null; chatId: string; executed: boolean; streaming: boolean;
  enabled: boolean; used?: SchemaMemoryUse;
}) {
  const [entries, setEntries] = useState<Entry[]>([]);
  const [summary, setSummary] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [version, setVersion] = useState(0);

  useEffect(() => { setSummary(""); setNotice(""); }, [domain, chatId]);

  useEffect(() => {
    let active = true;
    setEntries([]); setError("");
    if (!domain) return;
    request<{ items: Entry[] }>(`/schema-memory/entries?domain=${encodeURIComponent(domain)}&limit=20`)
      .then((data) => { if (active) setEntries(data.items); })
      .catch((err) => { if (active) setError(err instanceof Error ? err.message : "Could not load Schema Memory."); });
    return () => { active = false; };
  }, [domain, chatId, version]);

  async function save() {
    setBusy(true); setError(""); setNotice("");
    try {
      await request("/schema-memory/from-chat", { method: "POST", body: JSON.stringify({
        session_id: chatId, domain, intent_summary: summary.trim(),
      }) });
      setVersion((value) => value + 1);
      setNotice("Analysis saved. Start a new chat to test recall.");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not save analysis."); }
    finally { setBusy(false); }
  }

  async function remove(id: string) {
    setBusy(true); setError("");
    try { await request(`/schema-memory/entries/${id}`, { method: "DELETE" }); setVersion((v) => v + 1); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not remove memory."); }
    finally { setBusy(false); }
  }

  return <details className="mb-3 rounded-xl border border-sand-strong/70 bg-card p-3 text-sm">
    <summary className="cursor-pointer font-medium text-ink">Schema Memory · {entries.length} saved
      <span className="ml-2 text-xs text-slate">{enabled ? "On for the next message" : "Off"}</span>
    </summary>
    <div className="mt-3 max-h-64 space-y-3 overflow-y-auto">
      <p className="text-xs text-slate">Past analyses for {domain ?? "your selected dataset"}. Review the result and scope before saving.</p>
      {used && <div className="rounded-lg bg-ember/5 p-2 text-xs">
        <strong>Last request:</strong> {!used.enabled ? " Schema Memory was off." : used.entries.length === 0
          ? " No matching past analyses were found." : ` ${used.entries.length} past analyses supplied.`}
        {used.entries.map((entry) => <p key={entry.memory_id} className="mt-1">{entry.intent_summary} · Source: {entry.session_id}</p>)}
      </div>}
      {entries.length === 0 && <p className="text-xs text-slate">No saved analyses yet. Execute and review an analysis, then save it here.</p>}
      {entries.map((entry) => <div key={entry.memory_id} className="flex items-start justify-between gap-3 border-b border-sand-strong/40 pb-2">
        <div><p>{entry.intent_summary}</p><p className="text-xs text-slate">Source: {entry.session_id}</p></div>
        <button type="button" disabled={busy || streaming} onClick={() => remove(entry.memory_id)} className="text-xs text-slate underline disabled:opacity-50">Remove</button>
      </div>)}
      <label className="block text-xs text-slate">Analysis scope to remember
        <input value={summary} onChange={(event) => setSummary(event.target.value)} maxLength={2000}
          placeholder="e.g. 2013 beach samples; all dates; violation=True"
          className="mt-1 w-full rounded-lg border border-sand-strong/70 bg-card px-3 py-2 text-sm text-ink" />
      </label>
      <button type="button" onClick={save} disabled={!executed || !chatId || !domain || !summary.trim() || busy || streaming}
        className="rounded-lg bg-ember px-3 py-2 text-xs font-medium text-white disabled:opacity-40">{busy ? "Saving…" : "Save reviewed analysis"}</button>
      {!executed && <p className="text-xs text-slate">Saving becomes available after the analysis script executes.</p>}
      {error && <p role="alert" className="text-xs text-red-600">{error}</p>}
      {notice && <p role="status" className="text-xs text-slate">{notice}</p>}
    </div>
  </details>;
}
