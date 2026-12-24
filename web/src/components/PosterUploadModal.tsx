"use client";

import React, { useState } from "react";
import { Camera, Upload, X } from "lucide-react";
import { uploadPoster } from "@/lib/api";
import type { Opportunity } from "@/lib/types";

interface Props {
  open: boolean;
  onClose: () => void;
  onUploaded: (opp: Opportunity) => void;
}

export function PosterUploadModal({ open, onClose, onUploaded }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [city, setCity] = useState("");
  const [notes, setNotes] = useState("");
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      const opp = await uploadPoster(file, city || undefined, notes || undefined);
      onUploaded(opp);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <form
        onSubmit={handleSubmit}
        className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-950 p-6 shadow-2xl"
      >
        <div className="flex items-center justify-between border-b border-slate-800 pb-3">
          <h2 className="flex items-center gap-2 text-base font-bold text-white">
            <Camera className="h-4 w-4 text-amber-400" />
            Poster / Hoarding OCR Upload
          </h2>
          <button type="button" onClick={onClose} className="text-slate-400 hover:text-white">
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mt-4 space-y-3">
          <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-slate-700 bg-slate-900/60 p-6 text-center hover:border-emerald-500">
            <Upload className="h-6 w-6 text-slate-400" />
            <span className="mt-2 text-xs text-slate-300">
              {file ? file.name : "Select walk-in poster, college notice, or WhatsApp screenshot"}
            </span>
            <input
              type="file"
              accept="image/*"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="hidden"
            />
          </label>

          <input
            type="text"
            placeholder="City / State hint (optional, e.g. Pune)"
            value={city}
            onChange={(e) => setCity(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white placeholder-slate-500"
          />

          <input
            type="text"
            placeholder="Extra notes (optional)"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white placeholder-slate-500"
          />

          {error && <p className="text-xs text-rose-400">{error}</p>}

          <button
            type="submit"
            disabled={!file || uploading}
            className="w-full rounded-xl bg-amber-500 py-2.5 text-sm font-semibold text-slate-950 hover:bg-amber-400 disabled:opacity-40"
          >
            {uploading ? "Extracting Walk-In Details..." : "Extract & Add to Walk-In Drives"}
          </button>
        </div>
      </form>
    </div>
  );
}
