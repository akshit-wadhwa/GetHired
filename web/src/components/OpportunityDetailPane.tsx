"use client";

import React, { useEffect, useState } from "react";
import {
  Bookmark,
  Calendar,
  Check,
  CheckCircle2,
  Copy,
  ExternalLink,
  UserPlus,
  X,
  XCircle,
} from "lucide-react";
import type { ActionStatus, GroupedOpportunity, Opportunity } from "@/lib/types";
import { USER_COLLEGE_NAME, fetchOpportunityDetail, timeAgo } from "@/lib/api";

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
  const [fullRawText, setFullRawText] = useState<string | null>(null);

  useEffect(() => {
    setFullRawText(null);
    if (!opp) return;
    if (opp.raw_text) {
      setFullRawText(opp.raw_text);
      return;
    }
    let cancelled = false;
    fetchOpportunityDetail(opp.id)
      .then((detail) => {
        if (!cancelled && detail.raw_text) {
          setFullRawText(detail.raw_text);
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [opp?.id, opp?.raw_text]);

  const copyQuick = async (label: string, text: string) => {
    await navigator.clipboard.writeText(text);
    setCopiedField(label);
    setTimeout(() => setCopiedField(null), 1500);
  };

  if (!opp) {
    return (
      <div className="flex h-full min-h-[420px] items-center justify-center rounded-lg border border-slate-200 bg-white p-8 text-center">
        <div>
          <p className="text-sm font-medium text-slate-600">
            Select a listing to view details
          </p>
          <p className="mt-1.5 text-xs text-slate-400">
            Shortcuts: J / K to move · S to save · X to dismiss · Enter to apply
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

  const statusLabel = {
    ELIGIBLE: "Final Year Eligible",
    UNCLEAR: "Check JD / Unclear",
    NOT_ELIGIBLE: "Graduated Only",
  }[opp.final_year_status];

  const statusDot = {
    ELIGIBLE: "bg-emerald-600",
    UNCLEAR: "bg-amber-500",
    NOT_ELIGIBLE: "bg-rose-600",
  }[opp.final_year_status];

  const comp = opp.stipend_or_salary || "Not mentioned";

  return (
    <div className="flex flex-col rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
      {/* Header */}
      <div className="flex items-start justify-between gap-4 border-b border-slate-200 pb-5">
        <div>
          <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
            <span className="font-semibold text-slate-800">{opp.company_name}</span>
            <span className="text-slate-300">·</span>
            <span>{opp.primary_source}</span>
            <span className="text-slate-300">·</span>
            <span>{timeAgo(opp.detected_at)}</span>
            {opp.is_official_ats && (
              <>
                <span className="text-slate-300">·</span>
                <span className="font-medium text-slate-700">Official ATS</span>
              </>
            )}
          </div>

          <h2 className="mt-2 text-xl font-semibold tracking-tight text-slate-900">
            {opp.title}
          </h2>

          <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-slate-600">
            <span className="inline-flex items-center gap-1.5 font-medium text-slate-800">
              <span className={`h-2 w-2 rounded-full ${statusDot}`} />
              {statusLabel}
            </span>
            <span>
              Location:{" "}
              <span className="font-medium text-slate-900">
                {opp.groupedCities.length > 0 ? opp.groupedCities.join(", ") : opp.location_type}
              </span>
            </span>
            <span>
              Experience: <span className="font-medium text-slate-900">{opp.experience_required}</span>
            </span>
            <span>
              Compensation: <span className="font-medium text-slate-900">{comp}</span>
            </span>
          </div>
        </div>

        {onCloseMobile && (
          <button
            type="button"
            onClick={onCloseMobile}
            className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900 lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        )}
      </div>

      {/* Actions */}
      <div className="my-4 flex flex-wrap items-center gap-2">
        {applyUrl && (
          <a
            href={applyUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 rounded-md bg-slate-900 px-4 py-2 text-xs font-semibold text-white transition hover:bg-slate-800"
          >
            Apply Now <ExternalLink className="h-3.5 w-3.5" />
          </a>
        )}

        <button
          type="button"
          onClick={() => onOpenReferral(opp)}
          className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 transition hover:bg-slate-50"
        >
          <UserPlus className="h-3.5 w-3.5" /> Get Referral
        </button>

        <button
          type="button"
          onClick={() => onAction(opp.groupedIds, "SAVED")}
          className={`inline-flex items-center gap-1.5 rounded-md border px-3 py-2 text-xs font-medium transition ${
            opp.user_status === "SAVED"
              ? "border-amber-400 bg-amber-50 text-amber-800"
              : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
          }`}
        >
          <Bookmark className="h-3.5 w-3.5" />
          {opp.user_status === "SAVED" ? "Saved" : "Save"}
        </button>

        <button
          type="button"
          onClick={() => onAction(opp.groupedIds, "APPLIED")}
          className={`inline-flex items-center gap-1.5 rounded-md border px-3 py-2 text-xs font-medium transition ${
            opp.user_status === "APPLIED"
              ? "border-emerald-500 bg-emerald-50 text-emerald-800"
              : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
          }`}
        >
          <CheckCircle2 className="h-3.5 w-3.5" />
          {opp.user_status === "APPLIED" ? "Applied" : "Mark Applied"}
        </button>

        <button
          type="button"
          onClick={() => onAction(opp.groupedIds, "DISMISSED")}
          className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-500 transition hover:border-slate-300 hover:text-slate-800"
        >
          <XCircle className="h-3.5 w-3.5" /> Dismiss
        </button>
      </div>

      {/* Quick Copy Bar */}
      <div className="mb-4 flex flex-wrap items-center gap-2 border-y border-slate-200 py-2.5 text-xs">
        <span className="font-medium text-slate-500">Quick copy:</span>
        {[
          { label: "Degree", val: `MCA Final Year (${USER_COLLEGE_NAME}, 2027)` },
          { label: "Skills", val: "Java, Spring Boot, Python, SQL, PostgreSQL, REST API, Full Stack" },
          { label: "College", val: USER_COLLEGE_NAME },
        ].map((item) => (
          <button
            key={item.label}
            type="button"
            onClick={() => copyQuick(item.label, item.val)}
            className="inline-flex items-center gap-1 rounded border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-medium text-slate-700 hover:border-slate-300 hover:bg-slate-100"
          >
            {copiedField === item.label ? (
              <Check className="h-3 w-3 text-emerald-600" />
            ) : (
              <Copy className="h-3 w-3 text-slate-400" />
            )}
            {copiedField === item.label ? "Copied" : item.label}
          </button>
        ))}
      </div>

      {/* Walk-In Details */}
      {opp.category === "WALK_IN" && (opp.walkin_datetime || opp.walkin_venue) && (
        <div className="mb-4 rounded-md border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
          {opp.walkin_datetime && (
            <div className="flex items-center gap-1.5 font-semibold">
              <Calendar className="h-3.5 w-3.5 text-amber-700" />
              <span>{opp.walkin_datetime}</span>
            </div>
          )}
          {opp.walkin_venue && <div className="mt-1 text-amber-800">{opp.walkin_venue}</div>}
        </div>
      )}

      {/* Eligibility & Skills */}
      <div className="mb-4 space-y-3 text-xs">
        <p className="text-slate-600">
          <span className="font-semibold text-slate-800">Eligibility note:</span>{" "}
          {opp.eligibility_reason}
        </p>

        {opp.matched_skills.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {opp.matched_skills.map((skill) => (
              <span
                key={skill}
                className="rounded border border-slate-200 bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700"
              >
                {skill}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Job Description */}
      <div>
        <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
          Job Description
        </h4>
        <div className="max-h-[380px] overflow-y-auto rounded-md border border-slate-200 bg-slate-50 p-4 text-sm leading-relaxed text-slate-800 whitespace-pre-wrap">
          {fullRawText || opp.summary}
        </div>
      </div>
    </div>
  );
}
