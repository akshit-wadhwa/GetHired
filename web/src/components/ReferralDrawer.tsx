"use client";

import React, { useState } from "react";
import {
  Check,
  Copy,
  ExternalLink,
  Search,
  Sparkles,
  UserPlus,
  X,
} from "lucide-react";
import type {
  ContactType,
  Opportunity,
  ReferralDraftResponse,
  ReferralStatus,
} from "@/lib/types";
import {
  USER_COLLEGE_NAME,
  createReferral,
  draftReferral,
} from "@/lib/api";

interface Props {
  opp: Opportunity | null;
  onClose: () => void;
  onSaved: () => void;
}

export function ReferralDrawer({ opp, onClose, onSaved }: Props) {
  const [targetName, setTargetName] = useState("");
  const [profileUrl, setProfileUrl] = useState("");
  const [targetType, setTargetType] = useState<ContactType>("ALUMNI");
  const [draft, setDraft] = useState<ReferralDraftResponse | null>(null);
  const [loadingDraft, setLoadingDraft] = useState(false);
  const [saving, setSaving] = useState(false);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [savedToast, setSavedToast] = useState(false);

  if (!opp) return null;

  const company = opp.company_name;
  const xrayQueries = [
    {
      label: "College Alumni",
      type: "ALUMNI" as ContactType,
      query: `site:linkedin.com/in "${company}" "${USER_COLLEGE_NAME}"`,
    },
    {
      label: "Role Peers (SDE / Engineers)",
      type: "ENGINEER" as ContactType,
      query: `site:linkedin.com/in "${company}" ("Software Engineer" OR "SDE" OR "Developer") "India" -jobs -recruiter`,
    },
    {
      label: "Campus / Tech Recruiters",
      type: "RECRUITER" as ContactType,
      query: `site:linkedin.com/in "${company}" ("University Recruiter" OR "Technical Recruiter" OR "Talent Acquisition") "India"`,
    },
  ];

  const handleGenerateDraft = async () => {
    setLoadingDraft(true);
    try {
      const res = await draftReferral({
        opportunity_id: opp.id,
        target_name: targetName.trim() || "there",
        target_type: targetType,
      });
      setDraft(res);
    } finally {
      setLoadingDraft(false);
    }
  };

  const handleCopy = async (text: string, key: string) => {
    await navigator.clipboard.writeText(text);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 1800);
  };

  const handleSaveToCRM = async (status: ReferralStatus) => {
    if (!targetName.trim()) return;
    setSaving(true);
    try {
      await createReferral({
        opportunity_id: opp.id,
        contact_name: targetName.trim(),
        profile_url: profileUrl.trim() || undefined,
        contact_type: targetType,
        status,
      });
      setSavedToast(true);
      onSaved();
      setTimeout(() => setSavedToast(false), 2000);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/70 backdrop-blur-sm">
      <div className="flex h-full w-full max-w-xl flex-col border-l border-slate-800 bg-slate-950 p-6 overflow-y-auto">
        <div className="flex items-start justify-between border-b border-slate-800 pb-4">
          <div>
            <span className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
              Smart Referral Outreach
            </span>
            <h2 className="mt-1 text-lg font-bold text-white">{opp.title}</h2>
            <p className="text-sm text-slate-400">{opp.company_name}</p>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* 1. One-Tap X-Ray Contact Finder */}
        <section className="mt-5">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-200">
            <Search className="h-4 w-4 text-sky-400" />
            1. One-Tap Google X-Ray Contact Finder
          </h3>
          <p className="mt-1 text-xs text-slate-400">
            Opens LinkedIn X-Ray results in Google (zero scraping, zero account risk).
          </p>
          <div className="mt-3 grid gap-2">
            {xrayQueries.map((item) => {
              const url = `https://www.google.com/search?q=${encodeURIComponent(item.query)}`;
              return (
                <a
                  key={item.label}
                  href={url}
                  target="_blank"
                  rel="noopener noreferrer"
                  onClick={() => setTargetType(item.type)}
                  className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-900/90 px-4 py-3 text-sm font-medium text-slate-200 transition hover:border-sky-500/50 hover:bg-slate-900"
                >
                  <span>{item.label}</span>
                  <ExternalLink className="h-4 w-4 text-sky-400" />
                </a>
              );
            })}
          </div>
        </section>

        {/* 2. AI Referral Message Generator */}
        <section className="mt-6 border-t border-slate-800 pt-5">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-200">
            <Sparkles className="h-4 w-4 text-emerald-400" />
            2. AI Referral Message Generator
          </h3>

          <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
            <input
              type="text"
              placeholder="Contact Name (e.g. Aarav)"
              value={targetName}
              onChange={(e) => setTargetName(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
            />
            <select
              value={targetType}
              onChange={(e) => setTargetType(e.target.value as ContactType)}
              className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
            >
              <option value="ALUMNI">College Alumni</option>
              <option value="ENGINEER">Role Peer (SDE/Engineer)</option>
              <option value="RECRUITER">Campus / Tech Recruiter</option>
            </select>
          </div>

          <input
            type="url"
            placeholder="LinkedIn Profile URL (optional, for CRM tracking)"
            value={profileUrl}
            onChange={(e) => setProfileUrl(e.target.value)}
            className="mt-3 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
          />

          <button
            type="button"
            onClick={handleGenerateDraft}
            disabled={loadingDraft}
            className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-500 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50"
          >
            <Sparkles className="h-4 w-4" />
            {loadingDraft ? "Generating Personalized Pitch..." : "Generate Referral Messages"}
          </button>

          {draft && (
            <div className="mt-4 space-y-4">
              <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                <div className="mb-2 flex items-center justify-between">
                  <span className="text-xs font-semibold text-emerald-300">
                    LinkedIn Connection Note ({draft.connection_note_length}/300 chars)
                  </span>
                  <button
                    type="button"
                    onClick={() => handleCopy(draft.connection_note, "note")}
                    className="inline-flex items-center gap-1 rounded-md bg-slate-800 px-2.5 py-1 text-xs text-slate-200 hover:bg-slate-700"
                  >
                    {copiedKey === "note" ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                    {copiedKey === "note" ? "Copied" : "Copy"}
                  </button>
                </div>
                <p className="text-sm leading-relaxed text-slate-200">{draft.connection_note}</p>
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                <div className="mb-2 flex items-center justify-between">
                  <span className="text-xs font-semibold text-sky-300">
                    Cold Email / LinkedIn DM
                  </span>
                  <button
                    type="button"
                    onClick={() => handleCopy(draft.cold_email_or_dm, "dm")}
                    className="inline-flex items-center gap-1 rounded-md bg-slate-800 px-2.5 py-1 text-xs text-slate-200 hover:bg-slate-700"
                  >
                    {copiedKey === "dm" ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                    {copiedKey === "dm" ? "Copied" : "Copy"}
                  </button>
                </div>
                <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-slate-200">
                  {draft.cold_email_or_dm}
                </pre>
              </div>
            </div>
          )}
        </section>

        {/* 3. Save to Referral CRM */}
        <section className="mt-6 border-t border-slate-800 pt-5">
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={!targetName.trim() || saving}
              onClick={() => handleSaveToCRM("TO_MESSAGE")}
              className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl border border-slate-700 bg-slate-800 px-3 py-2.5 text-xs font-semibold text-slate-200 hover:bg-slate-700 disabled:opacity-40"
            >
              <UserPlus className="h-4 w-4" /> Save as To-Message
            </button>
            <button
              type="button"
              disabled={!targetName.trim() || saving}
              onClick={() => handleSaveToCRM("SENT")}
              className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-emerald-500 px-3 py-2.5 text-xs font-semibold text-slate-950 hover:bg-emerald-400 disabled:opacity-40"
            >
              <Check className="h-4 w-4" /> Mark Sent (3d Follow-up)
            </button>
          </div>
          {savedToast && (
            <p className="mt-2 text-center text-xs font-medium text-emerald-400">
              Saved to Referral Tracker!
            </p>
          )}
        </section>
      </div>
    </div>
  );
}
