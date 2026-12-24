"use client";

import React from "react";
import { Bookmark, CheckCircle2, MapPin, ShieldCheck, Star } from "lucide-react";
import type { GroupedOpportunity } from "@/lib/types";
import { timeAgo } from "@/lib/api";

interface Props {
  opp: GroupedOpportunity;
  selected: boolean;
  onSelect: () => void;
}

export const OpportunityCard = React.memo(function OpportunityCard({
  opp,
  selected,
  onSelect,
}: Props) {
  const eligibilityBadge = {
    ELIGIBLE: {
      label: "FINAL YEAR",
      cls: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40",
    },
    UNCLEAR: {
      label: "CHECK JD",
      cls: "bg-amber-500/15 text-amber-300 border-amber-500/40",
    },
    NOT_ELIGIBLE: {
      label: "GRADUATED",
      cls: "bg-rose-500/15 text-rose-300 border-rose-500/40",
    },
  }[opp.final_year_status];

  const comp = opp.stipend_or_salary || "Not mentioned";
  const isMissingComp = comp.toLowerCase() === "not mentioned";
  const cityList =
    opp.location_type === "REMOTE"
      ? ["Remote"]
      : opp.groupedCities.length > 0
      ? opp.groupedCities
      : [opp.city_state || opp.location_type];

  return (
    <button
      type="button"
      onClick={onSelect}
      className={`w-full text-left rounded-2xl border p-4 transition-all ${
        selected
          ? "border-emerald-500/70 bg-slate-900 shadow-lg ring-1 ring-emerald-500/30"
          : "border-slate-800/90 bg-slate-900/60 hover:border-slate-700 hover:bg-slate-900/90"
      }`}
    >
      {/* Top Row: Eligibility + Timestamp */}
      <div className="mb-2 flex items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <span
            className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-bold tracking-wide ${eligibilityBadge.cls}`}
          >
            {eligibilityBadge.label}
          </span>
          {opp.is_watchlist && (
            <span title="Dream Company Watchlist" className="inline-flex shrink-0">
              <Star className="h-3.5 w-3.5 text-amber-400 fill-amber-400" />
            </span>
          )}
          {(opp.match_score ?? 0) > 0 && (
            <span className="rounded-full border border-indigo-500/30 bg-indigo-500/15 px-2 py-0.5 text-[10px] font-bold text-indigo-300">
              {opp.match_score}% Match
            </span>
          )}
          {opp.user_status === "SAVED" && (
            <Bookmark className="h-3.5 w-3.5 text-amber-400 fill-amber-400" />
          )}
          {opp.user_status === "APPLIED" && (
            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
          )}
        </div>
        <span className="text-[11px] text-slate-400">
          {timeAgo(opp.detected_at)} • {opp.primary_source}
        </span>
      </div>

      {/* Title & Company */}
      <h3 className="text-sm font-semibold leading-snug text-white line-clamp-2">
        {opp.title}
      </h3>
      <div className="mt-1 flex items-center gap-1.5 text-xs text-slate-300">
        <span className="font-medium text-slate-200 truncate">{opp.company_name}</span>
        {opp.is_official_ats && (
          <span title="Official ATS" className="inline-flex shrink-0">
            <ShieldCheck className="h-3.5 w-3.5 text-sky-400" />
          </span>
        )}
      </div>

      {/* Bottom Meta: Stipend + City Tags */}
      <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
        <span
          className={`rounded-md px-2 py-0.5 text-[11px] font-semibold border ${
            isMissingComp
              ? "border-slate-700 bg-slate-800/70 text-slate-400"
              : "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
          }`}
        >
          {isMissingComp ? "Stipend: N/A" : comp}
        </span>

        {cityList.slice(0, 3).map((city) => (
          <span
            key={city}
            className="inline-flex items-center gap-1 rounded-md border border-slate-800 bg-slate-950 px-2 py-0.5 text-[11px] text-slate-300"
          >
            <MapPin className="h-2.5 w-2.5 text-sky-400" />
            {city}
          </span>
        ))}
        {cityList.length > 3 && (
          <span className="text-[11px] text-slate-400">
            +{cityList.length - 3} cities
          </span>
        )}
      </div>
    </button>
  );
});
