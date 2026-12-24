"use client";

import React, { useState } from "react";
import {
  Bookmark,
  Calendar,
  Check,
  CheckCircle2,
  Copy,
  ExternalLink,
  MapPin,
  ShieldCheck,
  Sparkles,
  UserPlus,
  X,
  XCircle,
} from "lucide-react";
import type { ActionStatus, GroupedOpportunity, Opportunity } from "@/lib/types";
import { USER_COLLEGE_NAME, timeAgo } from "@/lib/api";

const CORE_STACK = new Set([
  "java",
  "spring boot",
  "python",
  "sql",
  "postgresql",
  "html",
  "css",
  "bootstrap",
  "rest api",
  "full stack",
]);

interface Props {
  opp: GroupedOpportunity | null;
  onAction: (ids: string[], status: ActionStatus) => void;
  onOpenReferral: (opp: Opportunity) => void;
  onCloseMobile?: () => void;
}

export function OpportunityDetailPane({
  opp,
  onAction,
  onOpenReferral,
  onCloseMobile,
}: Props) {
  const [copiedField, setCopiedField] = useState<string | null>(null);

  const copyQuick = async (label: string, text: string) => {
    await navigator.clipboard.writeText(text);
    setCopiedField(label);
    setTimeout(() => setCopiedField(null), 1500);
  };

  if (!opp) {
    return (
      <div className="flex h-full min-h-[420px] items-center justify-center rounded-2xl border border-slate-800 bg-slate-900/40 p-8 text-center">
        <div>
          <p className="text-sm font-medium text-slate-300">
            Select a listing on the left to inspect full JD & actions
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Tip: Use <kbd className="rounded bg-slate-800 px-1.5 py-0.5 text-slate-300">J</kbd> /{" "}
            <kbd className="rounded bg-slate-800 px-1.5 py-0.5 text-slate-300">K</kbd> to navigate,{" "}
            <kbd className="rounded bg-slate-800 px-1.5 py-0.5 text-slate-300">S</kbd> to save,{" "}
            <kbd className="rounded bg-slate-800 px-1.5 py-0.5 text-slate-300">X</kbd> to dismiss,{" "}
            <kbd className="rounded bg-slate-800 px-1.5 py-0.5 text-slate-300">Enter</kbd> to apply.
          </p>
        </div>
      </div>
    );
  }

  const applyUrl =
    opp.direct_apply_url && opp.direct_apply_url.startsWith("http")
      ? opp.direct_apply_url
      : opp.source_url && opp.source_url.startsWith("http")
      ? opp.source_url
      : null;

  const eligibilityBadge = {
    ELIGIBLE: {
      label: "FINAL YEAR ELIGIBLE",
      cls: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40",
    },
    UNCLEAR: {
      label: "CHECK JD / UNCLEAR",
      cls: "bg-amber-500/15 text-amber-300 border-amber-500/40",
    },
    NOT_ELIGIBLE: {
      label: "GRADUATED ONLY",
      cls: "bg-rose-500/15 text-rose-300 border-rose-500/40",
    },
  }[opp.final_year_status];

  const comp = opp.stipend_or_salary || "Not mentioned";
  const isMissingComp = comp.toLowerCase() === "not mentioned";

  return (
    <div className="flex flex-col rounded-2xl border border-slate-800 bg-slate-900/80 p-6 shadow-xl">
      {/* Header */}
      <div className="flex items-start justify-between gap-4 border-b border-slate-800 pb-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${eligibilityBadge.cls}`}
            >
              {eligibilityBadge.label}
            </span>
            <span
              className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
                isMissingComp
                  ? "border-slate-700 bg-slate-800 text-slate-400"
                  : "border-emerald-500/40 bg-emerald-500/15 text-emerald-300"
              }`}
            >
              {isMissingComp ? "Stipend: Not mentioned" : comp}
            </span>
            {opp.is_official_ats && (
              <span className="inline-flex items-center gap-1 rounded-full border border-sky-500/30 bg-sky-500/10 px-2 py-0.5 text-[11px] font-medium text-sky-300">
                <ShieldCheck className="h-3 w-3" /> Official ATS
              </span>
            )}
          </div>

          <h2 className="mt-3 text-xl font-bold text-white">{opp.title}</h2>
          <p className="mt-1 text-sm text-slate-300">
            <span className="font-semibold text-white">{opp.company_name}</span> •{" "}
            {opp.experience_required} • Detected {timeAgo(opp.detected_at)} via{" "}
            <span className="text-slate-200">{opp.primary_source}</span>
          </p>

          {opp.groupedCities.length > 0 && (
            <div className="mt-2 flex flex-wrap items-center gap-1.5">
              {opp.groupedCities.map((c) => (
                <span
                  key={c}
                  className="inline-flex items-center gap-1 rounded-md border border-slate-800 bg-slate-950 px-2 py-0.5 text-xs text-slate-300"
                >
                  <MapPin className="h-3 w-3 text-sky-400" />
                  {c}
                </span>
              ))}
            </div>
          )}
        </div>

        {onCloseMobile && (
          <button
            type="button"
            onClick={onCloseMobile}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        )}
      </div>

      {/* Primary Action Bar */}
      <div className="my-4 flex flex-wrap items-center gap-2.5">
        {applyUrl && (
          <a
            href={applyUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-500 px-4 py-2.5 text-xs font-bold text-slate-950 transition hover:bg-emerald-400"
          >
            Direct Apply <ExternalLink className="h-3.5 w-3.5" />
          </a>
        )}

        <button
          type="button"
          onClick={() => onOpenReferral(opp)}
          className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-500/40 bg-indigo-500/15 px-3.5 py-2.5 text-xs font-semibold text-indigo-200 transition hover:bg-indigo-500/25"
        >
          <UserPlus className="h-3.5 w-3.5" /> Get Referral
        </button>

        <button
          type="button"
          onClick={() => onAction(opp.groupedIds, "SAVED")}
          className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-2.5 text-xs font-semibold transition ${
            opp.user_status === "SAVED"
              ? "border-amber-500/50 bg-amber-500/20 text-amber-300"
              : "border-slate-700 bg-slate-800 text-slate-300 hover:bg-slate-700"
          }`}
        >
          <Bookmark className="h-3.5 w-3.5" />
          {opp.user_status === "SAVED" ? "Saved" : "Save (S)"}
        </button>

        <button
          type="button"
          onClick={() => onAction(opp.groupedIds, "APPLIED")}
          className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-2.5 text-xs font-semibold transition ${
            opp.user_status === "APPLIED"
              ? "border-emerald-500/50 bg-emerald-500/20 text-emerald-300"
              : "border-slate-700 bg-slate-800 text-slate-300 hover:bg-slate-700"
          }`}
        >
          <CheckCircle2 className="h-3.5 w-3.5" />
          {opp.user_status === "APPLIED" ? "Applied" : "Mark Applied"}
        </button>

        <button
          type="button"
          onClick={() => onAction(opp.groupedIds, "DISMISSED")}
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-800 px-3 py-2.5 text-xs font-semibold text-slate-300 transition hover:border-rose-500/40 hover:bg-rose-500/15 hover:text-rose-300"
        >
          <XCircle className="h-3.5 w-3.5" /> Dismiss (X)
        </button>
      </div>

      {/* 1-Click Autofill Profile Bar */}
      <div className="mb-4 flex flex-wrap items-center gap-1.5 rounded-xl border border-slate-800 bg-slate-950/70 px-3 py-2">
        <span className="mr-1 text-[11px] font-semibold text-slate-400">Quick Copy:</span>
        {[
          { label: "Degree", val: `MCA Final Year (${USER_COLLEGE_NAME}, 2027)` },
          { label: "Skills", val: "Java, Spring Boot, Python, SQL, PostgreSQL, REST API, Full Stack" },
          { label: "College", val: USER_COLLEGE_NAME },
        ].map((item) => (
          <button
            key={item.label}
            type="button"
            onClick={() => copyQuick(item.label, item.val)}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2 py-1 text-[11px] text-slate-300 hover:border-emerald-500/40 hover:text-emerald-200"
          >
            {copiedField === item.label ? (
              <Check className="h-3 w-3 text-emerald-400" />
            ) : (
              <Copy className="h-3 w-3 text-slate-400" />
            )}
            {copiedField === item.label ? "Copied!" : item.label}
          </button>
        ))}
      </div>

      {/* Walk-In Details */}
      {opp.category === "WALK_IN" && (opp.walkin_datetime || opp.walkin_venue) && (
        <div className="mb-4 rounded-xl border border-amber-500/30 bg-amber-500/10 p-3.5 text-xs text-amber-100">
          {opp.walkin_datetime && (
            <div className="flex items-center gap-1.5 font-semibold">
              <Calendar className="h-4 w-4 text-amber-300" />
              <span>{opp.walkin_datetime}</span>
            </div>
          )}
          {opp.walkin_venue && <div className="mt-1 text-amber-200/90">{opp.walkin_venue}</div>}
        </div>
      )}

      {/* Eligibility Proof */}
      <div className="mb-4 rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-3 text-xs text-slate-300">
        <span className="inline-flex items-center gap-1.5 font-semibold text-emerald-300">
          <Sparkles className="h-3.5 w-3.5" /> Eligibility Reason:
        </span>{" "}
        {opp.eligibility_reason}
      </div>

      {/* Matched Skills */}
      {opp.matched_skills.length > 0 && (
        <div className="mb-4">
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
            Matched Tech Stack
          </h4>
          <div className="flex flex-wrap gap-1.5">
            {opp.matched_skills.map((skill) => {
              const isCore = CORE_STACK.has(skill.toLowerCase());
              return (
                <span
                  key={skill}
                  className={`rounded-md px-2.5 py-1 text-xs font-medium border ${
                    isCore
                      ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
                      : "border-slate-700 bg-slate-800/70 text-slate-300"
                  }`}
                >
                  {skill}
                </span>
              );
            })}
          </div>
        </div>
      )}

      {/* Full JD / Summary */}
      <div>
        <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
          Job Description
        </h4>
        <div className="max-h-[360px] overflow-y-auto rounded-xl border border-slate-800 bg-slate-950/70 p-4 text-sm leading-relaxed text-slate-300 whitespace-pre-wrap">
          {opp.raw_text || opp.summary}
        </div>
      </div>
    </div>
  );
}
