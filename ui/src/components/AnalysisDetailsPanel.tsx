"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";

export function AnalysisDetailsPanel({ open, visible, tab, onTabChange, onClose, analysis, memory }: {
  open: boolean; visible: boolean; tab: "analysis" | "memory";
  onTabChange: (tab: "analysis" | "memory") => void; onClose: () => void;
  analysis: ReactNode; memory: ReactNode;
}) {
  const [mobile, setMobile] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const media = window.matchMedia("(max-width: 1023px)");
    const update = () => setMobile(media.matches);
    update(); media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);
  useEffect(() => {
    if (mobile && open && dialog.current && !dialog.current.open) dialog.current.showModal();
  }, [mobile, open]);
  const content = <>
    <div className="flex items-center justify-between gap-2 border-b border-sand-strong/60 p-3">
      <div role="tablist" aria-label="Analysis details" className="flex rounded-lg bg-sand-strong/20 p-1">
        {(["analysis", "memory"] as const).map((value) => <button key={value} type="button"
          tabIndex={tab === value ? 0 : -1}
          onKeyDown={(event) => {
            if (["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) {
              event.preventDefault();
              const next = event.key === "Home" ? "analysis" : event.key === "End" ? "memory" : value === "analysis" ? "memory" : "analysis";
              onTabChange(next); document.getElementById(`details-tab-${next}`)?.focus();
            }
          }}
          role="tab" id={`details-tab-${value}`} aria-selected={tab === value} aria-controls={`details-${value}`}
          onClick={() => onTabChange(value)}
          className={`rounded-md px-3 py-2 text-xs font-medium transition ${tab === value ? "bg-card text-ember shadow-sm" : "text-slate hover:text-ink"}`}>
          {value === "analysis" ? "Analysis" : "Schema Memory"}
        </button>)}
      </div>
      <button type="button" onClick={onClose} aria-label="Close details" className="rounded-lg px-2 py-1 text-xl text-slate hover:bg-sand-strong/30">×</button>
    </div>
    <div role="tabpanel" id={`details-${tab}`} aria-labelledby={`details-tab-${tab}`}
      className="min-h-0 flex-1 overflow-y-auto p-3">{tab === "analysis" ? analysis : memory}</div>
  </>;
  if (mobile) return open ? <dialog ref={dialog} aria-label="Analysis and Schema Memory details"
    onCancel={onClose} onClick={(event) => { if (event.target === event.currentTarget) onClose(); }}
    className="fixed inset-y-0 left-auto right-0 m-0 h-dvh max-h-none w-[min(420px,100vw)] max-w-none border-0 bg-card p-0 text-ink shadow-xl backdrop:bg-black/40">
    <div className="flex h-full flex-col">{content}</div>
  </dialog> : null;
  return visible ? <aside aria-label="Analysis and Schema Memory details" className="hidden min-h-0 overflow-hidden rounded-xl border border-sand-strong/60 bg-card lg:flex lg:flex-col">{content}</aside> : null;
}
