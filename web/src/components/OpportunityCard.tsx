"use client";

import React from "react";
import { Bookmark, CheckCircle2 } from "lucide-react";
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
  const statusDot = {
    ELIGIBLE: "bg-emerald-600",
    UNCLEAR: "bg-amber-500",
    NOT_ELIGIBLE: "bg-rose-600",
  }[opp.final_year_status];

  const statusText = {
    ELIGIBLE: "Final Year",
    UNCLEAR: "Check JD",
    NOT_ELIGIBLE: "Graduated",
  }[opp.final_year_status];

  const comp = opp.stipend_or_salary || "Not mentioned";
  const compDisplay = comp.toLowerCase() === "not mentioned" ? "Stipend N/A" : comp;

  const locationDisplay =
    opp.location_type === "REMOTE"
      ? "Remote"
      : opp.groupedCities.length > 1
      ? `${opp.groupedCities[0]} +${opp.groupedCities.length - 1}`
      : opp.groupedCities[0] || opp.city_state || opp.location_type;

  return (
    <button
      type="button"
      onClick={onSelect}
      className={`w-full text-left rounded-lg border px-4 py-3.5 transition-colors ${
        selected
          ? "border-slate-900 bg-white shadow-sm ring-1 ring-slate-900/10"
          : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50/70"
      }`}
    >
      {/* Row 1: Company + Time */}
      <div className="flex items-center justify-between gap-2 text-xs text-slate-500">
        <div className="flex items-center gap-1.5 min-w-0">
          <span className="font-semibold text-slate-700 truncate">{opp.company_name}</span>
          {opp.is_official_ats && (
            <span className="text-[10px] font-medium text-slate-500">• ATS</span>
          )}
          {opp.user_status === "SAVED" && (
            <Bookmark className="h-3 w-3 shrink-0 text-amber-500 fill-amber-500" />
          )}
          {opp.user_status === "APPLIED" && (
            <CheckCircle2 className="h-3 w-3 shrink-0 text-emerald-600" />
          )}
        </div>
        <span className="shrink-0 text-[11px] font-medium text-slate-500">
          {timeAgo(opp.detected_at)}
        </span>
      </div>

      {/* Row 2: Role Title */}
      <h3 className="mt-1 text-sm font-semibold leading-snug text-slate-900 line-clamp-2">
        {opp.title}
      </h3>

      {/* Row 3: Clean Inline Metadata */}
      <div className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-slate-600">
        <span className="inline-flex items-center gap-1.5 font-medium">
          <span className={`h-1.5 w-1.5 rounded-full ${statusDot}`} />
          {statusText}
        </span>
        <span className="text-slate-300">·</span>
        <span className="truncate max-w-[140px]">{locationDisplay}</span>
        <span className="text-slate-300">·</span>
        <span className={compDisplay === "Stipend N/A" ? "text-slate-500" : "text-slate-900 font-semibold"}>
          {compDisplay}
        </span>
        {(opp.match_score ?? 0) >= 40 && (
          <>
            <span className="text-slate-300">·</span>
            <span className="text-slate-600 font-medium">{opp.match_score}% fit</span>
          </>
        )}
      </div>
    </button>
  );
});
