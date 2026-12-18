"use client";

import { ShieldCheck, Building2, Lock } from "lucide-react";

interface HeaderProps {
  placementCellMode: boolean;
  onTogglePlacementCell: () => void;
}

export default function Header({
  placementCellMode,
  onTogglePlacementCell,
}: HeaderProps) {
  return (
    <header className="border-b border-hairline bg-paper/90 backdrop-blur-sm sm:sticky sm:top-0 z-20">
      <div className="max-w-5xl mx-auto px-5 py-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-ink text-paper flex items-center justify-center shrink-0 shadow-sm">
            <ShieldCheck className="w-5 h-5 stroke-[2]" />
          </div>
          <div>
            <div className="flex items-center gap-2.5 flex-wrap">
              <span className="font-serif text-2xl tracking-tight text-ink leading-none">
                OfferShield
              </span>
              <span className="font-mono text-[11px] font-medium px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200 inline-flex items-center gap-1">
                <Lock className="w-3 h-3" />
                Stateless · Zero Storage
              </span>
            </div>
            <p className="text-xs text-ink-muted mt-0.5">
              Fake job &amp; internship triage for Indian students and placement cells
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={onTogglePlacementCell}
          className={`px-3.5 py-2 rounded-xl text-xs font-medium inline-flex items-center gap-2 transition-all border ${
            placementCellMode
              ? "bg-ink text-paper border-ink shadow-sm"
              : "bg-white text-ink-muted border-hairline hover:text-ink hover:border-stone-400"
          }`}
        >
          <Building2 className="w-3.5 h-3.5" />
          <span>Placement-Cell Mode</span>
          <span
            className={`w-2 h-2 rounded-full ${
              placementCellMode ? "bg-emerald-400" : "bg-stone-300"
            }`}
          />
        </button>
      </div>
    </header>
  );
}
