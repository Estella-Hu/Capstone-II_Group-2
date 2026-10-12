"use client";

import { useEffect, useState } from "react";
import { request } from "@/lib/api/base";
import type { SchemaMemoryUse } from "@/lib/types";

type Entry = { memory_id: string; session_id: string; intent_summary: string };

export function SchemaMemoryPanel({ domain, chatId, executed, streaming, enabled, used, hasMessages = false, historical = false }: {
  domain: string | null; chatId: string; executed: boolean; streaming: boolean;
  enabled: boolean; used?: SchemaMemoryUse; hasMessages?: boolean; historical?: boolean;
}) {
  const [entries, setEntries] = useState<Entry[]>([]);
  const [summary, setSummary] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [operation, setOperation] = useState<"save" | "remove" | null>(null);
  const [version, setVersion] = useState(0);

  useEffect(() => { setSummary(""); setNotice(""); }, [domain, chatId]);

  useEffect(() => {
    let active = true;
    setEntries([]); setError("");
    if (!domain) { setLoading(false); return; }
    setLoading(true);
    request<{ items: Entry[] }>(`/schema-memory/entries?domain=${encodeURIComponent(domain)}&limit=20`)
      .then((data) => { if (active) setEntries(data.items); })
      .catch((err) => { if (active) setError(err instanceof Error ? err.message : "Could not load Schema Memory."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [domain, chatId, version]);

  async function save() {
    setBusy(true); setOperation("save"); setError(""); setNotice("");
    try {
      await request("/schema-memory/from-chat", { method: "POST", body: JSON.stringify({
        session_id: chatId, domain, intent_summary: summary.trim(),
      }) });
      setVersion((value) => value + 1);
      setNotice("Analysis saved. Start a new chat to test recall.");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not save analysis."); }
    finally { setBusy(false); setOperation(null); }
  }

  async function remove(id: string) {
    setBusy(true); setOperation("remove"); setError("");
    try { await request(`/schema-memory/entries/${id}`, { method: "DELETE" }); setVersion((v) => v + 1); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not remove memory."); }
    finally { setBusy(false); setOperation(null); }
  }

  const lastStatus = !used ? hasMessages ? "Memory usage history is unavailable for this chat" : "No request in this chat yet" : used.pending
    ? streaming ? "Finding relevant memories…" : "Memory retrieval was not confirmed"
    : !used.enabled ? "Memory was off for this request"
    : used.entries.length === 0 ? "No matching memories found"
    : `${used.entries.length} saved ${used.entries.length === 1 ? "analysis" : "analyses"} supplied`;

  return <section aria-label="Schema Memory" className="mb-3 overflow-hidden rounded-xl border border-sand-strong/70 bg-card text-sm">
    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-sand-strong/40 px-4 py-3">
      <div className="flex items-center gap-2">
        <span aria-hidden="true" className="flex h-7 w-7 items-center justify-center rounded-lg bg-ember/10 text-ember">↺</span>
        <h2 className="font-medium text-ink">Schema Memory</h2>
      </div>
      <span className={`rounded-full px-2.5 py-1 text-xs font-medium ${enabled ? "bg-ember/10 text-ember" : "bg-sand-strong/30 text-slate"}`}>
        Next message · {enabled ? "ON" : "OFF"}
      </span>
    </div>
    <div className="space-y-3 px-4 py-3">
      <div aria-live="polite">
        <p className="text-xs font-medium uppercase tracking-wide text-slate">{historical ? "Selected request" : "Latest request"}</p>
        <p className="mt-1 font-medium text-ink">{lastStatus}</p>
      </div>
      {used && !used.pending && used.enabled && used.entries.length > 0 && <div className="max-h-44 space-y-2 overflow-y-auto">
        {used.entries.map((entry) => <div key={entry.memory_id} className="rounded-lg border border-ember/20 bg-ember/5 p-3">
          <p className="mb-1 text-xs font-medium text-ember">Scope supplied to the analysis</p>
          <p className="break-words leading-relaxed text-ink">{entry.intent_summary}</p>
          <p className="mt-2 break-all font-mono text-xs text-slate">Source chat · {entry.session_id}</p>
        </div>)}
        <p className="text-xs leading-relaxed text-slate">Supplied context does not guarantee it was followed. Compare the executed script and result with this scope.</p>
      </div>}
      {used && !used.pending && used.enabled && used.entries.length === 0 && <p className="text-xs text-slate">This request has no saved scope to reuse. The analysis may ask you to clarify.</p>}
      <details className="group border-t border-sand-strong/40 pt-3">
        <summary className="cursor-pointer text-xs font-medium text-ink">Saved analyses · {loading ? "Loading…" : `${entries.length} shown`} · {domain ?? "Select a dataset"}</summary>
        <div className="mt-3 max-h-56 space-y-3 overflow-y-auto">
          <p className="text-xs text-slate">Your latest 20 saved analyses for this dataset. Only relevant histories are supplied when memory is on.</p>
          {!loading && entries.length === 0 && <p className="text-xs text-slate">No saved analyses yet.</p>}
          {entries.map((entry) => <div key={entry.memory_id} className="rounded-lg border border-sand-strong/60 p-3">
            <p className="break-words leading-relaxed text-ink">{entry.intent_summary}</p>
            <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
              <p className="break-all font-mono text-xs text-slate">Source chat · {entry.session_id}</p>
              <button type="button" aria-label={`Remove saved analysis: ${entry.intent_summary}`} disabled={busy || streaming}
                onClick={() => remove(entry.memory_id)} className="text-xs text-slate underline hover:text-ember disabled:opacity-50">Remove</button>
            </div>
          </div>)}
        </div>
      </details>
      <details className="border-t border-sand-strong/40 pt-3">
        <summary className="cursor-pointer text-xs font-medium text-ink">Save this analysis</summary>
        <div className="mt-3 space-y-2">
          <p className="text-xs leading-relaxed text-slate">Check the executed result first. Describe the scope, filters, and definitions you want to reuse in a fresh chat.</p>
          <label className="block text-xs font-medium text-ink">Analysis scope to remember
            <textarea value={summary} onChange={(event) => setSummary(event.target.value)} maxLength={2000} rows={3}
              placeholder="e.g. 2013 beach samples; all dates; violation=True; no additional filters"
              className="mt-1 w-full resize-y rounded-lg border border-sand-strong/70 bg-card px-3 py-2 text-sm text-ink outline-none focus:border-ember/50 focus:ring-2 focus:ring-ember/20" />
          </label>
          <button type="button" onClick={save} disabled={!executed || !chatId || !domain || !summary.trim() || busy || streaming}
            className="rounded-lg bg-ember px-3 py-2 text-xs font-medium text-white disabled:opacity-40">{operation === "save" ? "Saving…" : "Save reviewed analysis"}</button>
          {!executed && <p className="text-xs text-slate">Run an analysis script before saving.</p>}
          {executed && <p className="text-xs text-slate">Script executed. Verify its scope and result before saving.</p>}
        </div>
      </details>
      {error && <p role="alert" className="text-xs text-red-600">{error}</p>}
      {notice && <p role="status" className="text-xs text-slate">{notice}</p>}
    </div>
  </section>;
}
