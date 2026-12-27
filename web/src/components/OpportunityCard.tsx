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
    ELIGIBLE: "bg-emerald-500",
    UNCLEAR: "bg-amber-400",
    NOT_ELIGIBLE: "bg-rose-500",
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
          ? "border-zinc-600 bg-zinc-900"
          : "border-zinc-800/80 bg-zinc-950 hover:border-zinc-700 hover:bg-zinc-900/60"
      }`}
    >
      {/* Row 1: Company + Time */}
      <div className="flex items-center justify-between gap-2 text-xs text-zinc-400">
        <div className="flex items-center gap-1.5 min-w-0">
          <span className="font-medium text-zinc-300 truncate">{opp.company_name}</span>
          {opp.is_official_ats && (
            <span className="text-[10px] text-zinc-500">• ATS</span>
          )}
          {opp.user_status === "SAVED" && (
            <Bookmark className="h-3 w-3 shrink-0 text-amber-400 fill-amber-400" />
          )}
          {opp.user_status === "APPLIED" && (
            <CheckCircle2 className="h-3 w-3 shrink-0 text-emerald-500" />
          )}
        </div>
        <span className="shrink-0 text-[11px] text-zinc-500">
          {timeAgo(opp.detected_at)}
        </span>
      </div>

      {/* Row 2: Role Title */}
      <h3 className="mt-1 text-sm font-medium leading-snug text-zinc-100 line-clamp-2">
        {opp.title}
      </h3>

      {/* Row 3: Clean Inline Metadata */}
      <div className="mt-2 flex flex-wrap items-center gap-x-2.5 gap-y-1 text-xs text-zinc-400">
        <span className="inline-flex items-center gap-1.5">
          <span className={`h-1.5 w-1.5 rounded-full ${statusDot}`} />
          {statusText}
        </span>
        <span className="text-zinc-700">·</span>
        <span className="truncate max-w-[140px]">{locationDisplay}</span>
        <span className="text-zinc-700">·</span>
        <span className={compDisplay === "Stipend N/A" ? "text-zinc-500" : "text-zinc-200 font-medium"}>
          {compDisplay}
        </span>
        {(opp.match_score ?? 0) >= 40 && (
          <>
            <span className="text-zinc-700">·</span>
            <span className="text-zinc-400">{opp.match_score}% fit</span>
          </>
        )}
      </div>
    </button>
  );
});
