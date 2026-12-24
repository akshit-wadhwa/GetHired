"use client";

import React, { useEffect, useState } from "react";
import { BellRing, ExternalLink, X } from "lucide-react";
import type { Referral, ReferralStatus } from "@/lib/types";
import { fetchReferrals, updateReferralStatus } from "@/lib/api";

interface Props {
  open: boolean;
  onClose: () => void;
}

const STATUSES: ReferralStatus[] = [
  "TO_MESSAGE",
  "SENT",
  "REPLIED",
  "REFERRED",
  "GHOSTED",
];

export function ReferralTrackerModal({ open, onClose }: Props) {
  const [referrals, setReferrals] = useState<Referral[]>([]);
  const [followUpOnly, setFollowUpOnly] = useState(false);
  const [loading, setLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const data = await fetchReferrals(followUpOnly);
      setReferrals(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (open) load();
  }, [open, followUpOnly]);

  if (!open) return null;

  const handleStatusChange = async (id: string, status: ReferralStatus) => {
    await updateReferralStatus(id, status);
    await load();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="flex max-h-[85vh] w-full max-w-4xl flex-col rounded-2xl border border-slate-800 bg-slate-950 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-6 py-4">
          <div>
            <h2 className="text-lg font-bold text-white">Referral CRM & Follow-Up Tracker</h2>
            <p className="text-xs text-slate-400">
              Contacts marked SENT automatically schedule a 3-day follow-up reminder.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-200">
              <input
                type="checkbox"
                checked={followUpOnly}
                onChange={(e) => setFollowUpOnly(e.target.checked)}
                className="accent-amber-400"
              />
              Pending Follow-ups Only
            </label>
            <button
              onClick={onClose}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-6">
          {loading ? (
            <p className="text-sm text-slate-400">Loading referrals...</p>
          ) : referrals.length === 0 ? (
            <p className="text-sm text-slate-400">
              No referrals tracked yet. Click &quot;Get Referral&quot; on any job card to start!
            </p>
          ) : (
            <div className="space-y-3">
              {referrals.map((r) => (
                <div
                  key={r.id}
                  className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-slate-900/70 p-4"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-white">{r.contact_name}</span>
                      <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-medium text-slate-300">
                        {r.contact_type}
                      </span>
                      {r.needs_follow_up && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/20 px-2 py-0.5 text-[10px] font-semibold text-amber-300 border border-amber-500/40">
                          <BellRing className="h-3 w-3" /> Follow-up Due
                        </span>
                      )}
                    </div>
                    <p className="mt-1 text-xs text-slate-400">
                      {r.opportunity_title} • <span className="text-slate-300">{r.company_name}</span>
                    </p>
                    {r.profile_url && (r.profile_url.startsWith("https://") || r.profile_url.startsWith("http://")) && (
                      <a
                        href={r.profile_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="mt-1 inline-flex items-center gap-1 text-xs text-sky-400 hover:underline"
                      >
                        LinkedIn Profile <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                  </div>

                  <select
                    value={r.status}
                    onChange={(e) => handleStatusChange(r.id, e.target.value as ReferralStatus)}
                    className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs font-semibold text-slate-200 focus:border-emerald-500 focus:outline-none"
                  >
                    {STATUSES.map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
