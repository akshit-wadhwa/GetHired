"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Bell,
  BellOff,
  Briefcase,
  Camera,
  GraduationCap,
  MapPin,
  Radio,
  RefreshCw,
  Rocket,
  Search,
  Users,
} from "lucide-react";
import type {
  ActionStatus,
  CategoryType,
  GroupedOpportunity,
  Opportunity,
} from "@/lib/types";
import {
  fetchOpportunities,
  fetchReferrals,
  getWsFeedUrl,
  setOpportunityAction,
} from "@/lib/api";
import { OpportunityCard } from "@/components/OpportunityCard";
import { OpportunityDetailPane } from "@/components/OpportunityDetailPane";
import { ReferralDrawer } from "@/components/ReferralDrawer";
import { ReferralTrackerModal } from "@/components/ReferralTrackerModal";
import { PosterUploadModal } from "@/components/PosterUploadModal";

const TABS: { id: CategoryType; label: string; icon: React.ReactNode }[] = [
  { id: "INTERNSHIP", label: "Internships", icon: <GraduationCap className="h-4 w-4" /> },
  { id: "JOB", label: "Jobs", icon: <Briefcase className="h-4 w-4" /> },
  { id: "WALK_IN", label: "Walk-In Drives", icon: <MapPin className="h-4 w-4" /> },
  { id: "STARTUP", label: "Startups", icon: <Rocket className="h-4 w-4" /> },
];

const SKILL_PILLS = [
  { label: "All Roles", value: "" },
  { label: "Java / Spring Boot", value: "java,spring" },
  { label: "Python / Backend", value: "python,django,fastapi,backend" },
  { label: "Full Stack", value: "full stack,react,node,mern,html,css" },
  { label: "SQL / Data", value: "sql,postgresql,data" },
];

const PAGE_SIZE = 24;

function groupOpportunities(items: Opportunity[]): GroupedOpportunity[] {
  const map = new Map<string, GroupedOpportunity>();
  for (const item of items) {
    const cleanCo = item.company_name.toLowerCase().replace(/[^a-z0-9]/g, "");
    const cleanTitle = item.title.toLowerCase().replace(/[^a-z0-9]/g, "");
    const key = `${cleanCo}|${cleanTitle}`;
    const city =
      item.location_type === "REMOTE"
        ? "Remote"
        : item.city_state || item.location_type;

    const existing = map.get(key);
    if (!existing) {
      map.set(key, {
        ...item,
        groupedCities: city ? [city] : [],
        groupedIds: [item.id],
      });
    } else {
      existing.groupedIds.push(item.id);
      if (city && !existing.groupedCities.includes(city)) {
        existing.groupedCities.push(city);
      }
    }
  }
  return Array.from(map.values());
}

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<CategoryType>("INTERNSHIP");
  const [skillFilter, setSkillFilter] = useState<string>("");
  const [locationScope, setLocationScope] = useState<string>("ALL_INDIA");
  const [cityFilter, setCityFilter] = useState<string>("");
  const [finalYearOnly, setFinalYearOnly] = useState<boolean>(false);
  const [stipendFilter, setStipendFilter] = useState<string>("");
  const [sourceFilter, setSourceFilter] = useState<string>("");
  const [searchInput, setSearchInput] = useState<string>("");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [statusFilter, setStatusFilter] = useState<string>("ACTIVE");
  const [sortBy, setSortBy] = useState<string>("newest");
  const [includeArchived, setIncludeArchived] = useState<boolean>(false);
  const [alertsEnabled, setAlertsEnabled] = useState<boolean>(false);

  const [items, setItems] = useState<Opportunity[]>([]);
  const [total, setTotal] = useState<number>(0);
  const [pendingItems, setPendingItems] = useState<Opportunity[]>([]);
  const [counts, setCounts] = useState<Record<CategoryType, number>>({
    INTERNSHIP: 0,
    JOB: 0,
    WALK_IN: 0,
    STARTUP: 0,
  });
  const [initialLoading, setInitialLoading] = useState<boolean>(true);
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false);
  const [loadingMore, setLoadingMore] = useState<boolean>(false);
  const [wsConnected, setWsConnected] = useState<boolean>(false);
  const [apiOnline, setApiOnline] = useState<boolean>(false);

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [mobileDetailOpen, setMobileDetailOpen] = useState<boolean>(false);
  const [referralOpp, setReferralOpp] = useState<Opportunity | null>(null);
  const [trackerOpen, setTrackerOpen] = useState<boolean>(false);
  const [posterOpen, setPosterOpen] = useState<boolean>(false);
  const [pendingFollowups, setPendingFollowups] = useState<number>(0);

  const activeTabRef = useRef(activeTab);
  activeTabRef.current = activeTab;
  const fetchSeqRef = useRef(0);
  const tabCacheRef = useRef<Partial<Record<CategoryType, { items: Opportunity[]; total: number }>>>({});

  const groupedItems = useMemo(() => {
    const tabOnly = items.filter((i) => i.category === activeTab);
    return groupOpportunities(tabOnly);
  }, [items, activeTab]);
  const selectedOpp = useMemo(
    () => groupedItems.find((g) => g.id === selectedId) || groupedItems[0] || null,
    [groupedItems, selectedId]
  );

  // Debounce search input
  useEffect(() => {
    const timer = setTimeout(() => setSearchQuery(searchInput), 350);
    return () => clearTimeout(timer);
  }, [searchInput]);

  const loadFeed = useCallback(async () => {
    const seq = ++fetchSeqRef.current;
    const reqTab = activeTab;
    const cached = tabCacheRef.current[reqTab];
    if (cached && !searchQuery && !skillFilter && !stipendFilter && !sourceFilter && !finalYearOnly) {
      setItems(cached.items);
      setTotal(cached.total);
    }
    setIsRefreshing(true);
    try {
      const data = await fetchOpportunities({
        category: reqTab,
        location_scope: locationScope,
        city: locationScope === "CITY" ? cityFilter : undefined,
        final_year_only: finalYearOnly,
        stipend_filter: stipendFilter || undefined,
        skill: skillFilter || undefined,
        include_archived: includeArchived,
        source: sourceFilter || undefined,
        search: searchQuery || undefined,
        status_filter: statusFilter,
        sort_by: sortBy,
        limit: PAGE_SIZE,
        offset: 0,
      });
      if (seq !== fetchSeqRef.current) return;
      setItems(data.items);
      setTotal(data.total);
      setCounts(data.counts_by_category);
      setPendingItems([]);
      setApiOnline(true);
      if (!searchQuery && !skillFilter && !stipendFilter && !sourceFilter && !finalYearOnly) {
        tabCacheRef.current[reqTab] = { items: data.items, total: data.total };
      }
      if (data.items.length > 0) {
        setSelectedId((prev) =>
          prev && data.items.some((i) => i.id === prev) ? prev : data.items[0].id
        );
      } else {
        setSelectedId(null);
      }

      // Prefetch the other tabs in the background for 0ms tab switching
      if (!searchQuery && !skillFilter && !stipendFilter && !sourceFilter && !finalYearOnly) {
        const otherTabs = TABS.map((t) => t.id).filter((t) => t !== reqTab && !tabCacheRef.current[t]);
        otherTabs.forEach((otherTab) => {
          fetchOpportunities({
            category: otherTab,
            location_scope: locationScope,
            city: locationScope === "CITY" ? cityFilter : undefined,
            final_year_only: finalYearOnly,
            stipend_filter: stipendFilter || undefined,
            skill: skillFilter || undefined,
            include_archived: includeArchived,
            source: sourceFilter || undefined,
            search: searchQuery || undefined,
            status_filter: statusFilter,
            sort_by: sortBy,
            limit: PAGE_SIZE,
            offset: 0,
          })
            .then((res) => {
              tabCacheRef.current[otherTab] = { items: res.items, total: res.total };
            })
            .catch(() => {});
        });
      }
    } catch {
      if (seq === fetchSeqRef.current) setApiOnline(false);
    } finally {
      if (seq === fetchSeqRef.current) {
        setInitialLoading(false);
        setIsRefreshing(false);
      }
    }
  }, [
    activeTab,
    locationScope,
    cityFilter,
    finalYearOnly,
    stipendFilter,
    skillFilter,
    includeArchived,
    sourceFilter,
    searchQuery,
    statusFilter,
    sortBy,
  ]);

  const loadMore = async () => {
    if (loadingMore || items.length >= total) return;
    setLoadingMore(true);
    try {
      const data = await fetchOpportunities({
        category: activeTab,
        location_scope: locationScope,
        city: locationScope === "CITY" ? cityFilter : undefined,
        final_year_only: finalYearOnly,
        stipend_filter: stipendFilter || undefined,
        skill: skillFilter || undefined,
        include_archived: includeArchived,
        source: sourceFilter || undefined,
        search: searchQuery || undefined,
        status_filter: statusFilter,
        sort_by: sortBy,
        limit: PAGE_SIZE,
        offset: items.length,
      });
      setItems((prev) => {
        const seen = new Set(prev.map((x) => x.id));
        const next = data.items.filter((x) => !seen.has(x.id));
        return [...prev, ...next];
      });
      setTotal(data.total);
    } finally {
      setLoadingMore(false);
    }
  };

  const loadFollowupCount = useCallback(async () => {
    try {
      const refs = await fetchReferrals(true);
      setPendingFollowups(refs.length);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    loadFeed();
  }, [loadFeed]);

  useEffect(() => {
    loadFollowupCount();
  }, [loadFollowupCount]);

  // Real-time WebSocket feed (disabled on HTTPS serverless deployments where WS isn't supported)
  useEffect(() => {
    const wsUrl = getWsFeedUrl();
    if (
      wsUrl.includes(".vercel.app") ||
      (typeof window !== "undefined" &&
        window.location.protocol === "https:" &&
        wsUrl.startsWith("ws://"))
    ) {
      return;
    }

    let ws: WebSocket | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout>;

    const connect = () => {
      try {
        ws = new WebSocket(wsUrl);
        ws.onopen = () => setWsConnected(true);
        ws.onclose = () => {
          setWsConnected(false);
          reconnectTimer = setTimeout(connect, 4000);
        };
        ws.onmessage = (event) => {
          try {
            const msg = JSON.parse(event.data);
            if (msg.event === "NEW_OPPORTUNITY" || msg.event === "UPDATED_OPPORTUNITY") {
              const opp: Opportunity = msg.data;
              if (msg.event === "NEW_OPPORTUNITY") {
                setCounts((prev) => ({
                  ...prev,
                  [opp.category]: (prev[opp.category] || 0) + 1,
                }));
              }
              if (opp.category === activeTabRef.current) {
                if (msg.event === "UPDATED_OPPORTUNITY") {
                  setItems((prev) => prev.map((i) => (i.id === opp.id ? opp : i)));
                } else {
                  setPendingItems((prev) =>
                    prev.some((i) => i.id === opp.id) ? prev : [opp, ...prev]
                  );
                  if (
                    alertsEnabled &&
                    typeof window !== "undefined" &&
                    "Notification" in window &&
                    Notification.permission === "granted"
                  ) {
                    const n = new Notification(`GetHired: ${opp.company_name}`, {
                      body: `${opp.title} • ${opp.stipend_or_salary || "Not mentioned"}`,
                    });
                    n.onclick = () => {
                      window.focus();
                      setSelectedId(opp.id);
                    };
                  }
                }
              }
            }
          } catch {
            // ignore
          }
        };
      } catch {
        setWsConnected(false);
      }
    };

    connect();
    return () => {
      clearTimeout(reconnectTimer);
      ws?.close();
    };
  }, []);

  // Quiet background polling fallback every 30s when WebSocket is unavailable
  useEffect(() => {
    if (wsConnected) return;
    const interval = setInterval(() => {
      loadFeed();
    }, 30000);
    return () => clearInterval(interval);
  }, [wsConnected, loadFeed]);

  const handleAction = useCallback(
    async (ids: string[], status: ActionStatus) => {
      await Promise.all(ids.map((id) => setOpportunityAction(id, status)));
      const idSet = new Set(ids);
      if (status === "DISMISSED" && statusFilter === "ACTIVE") {
        setItems((prev) => prev.filter((item) => !idSet.has(item.id)));
      } else {
        setItems((prev) =>
          prev.map((item) => (idSet.has(item.id) ? { ...item, user_status: status } : item))
        );
      }
    },
    [statusFilter]
  );

  // Keyboard Shortcuts: J/K (or ArrowDown/ArrowUp) to navigate, S to save, X to dismiss, Enter to apply
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (referralOpp || trackerOpen || posterOpen) return;
      if (groupedItems.length === 0) return;

      const idx = selectedOpp ? groupedItems.findIndex((g) => g.id === selectedOpp.id) : 0;

      if (e.key === "j" || e.key === "J" || e.key === "ArrowDown") {
        e.preventDefault();
        const next = groupedItems[Math.min(idx + 1, groupedItems.length - 1)];
        if (next) setSelectedId(next.id);
      } else if (e.key === "k" || e.key === "K" || e.key === "ArrowUp") {
        e.preventDefault();
        const prev = groupedItems[Math.max(idx - 1, 0)];
        if (prev) setSelectedId(prev.id);
      } else if ((e.key === "s" || e.key === "S") && selectedOpp) {
        e.preventDefault();
        handleAction(selectedOpp.groupedIds, "SAVED");
      } else if ((e.key === "x" || e.key === "X") && selectedOpp) {
        e.preventDefault();
        handleAction(selectedOpp.groupedIds, "DISMISSED");
      } else if (e.key === "Enter" && selectedOpp) {
        const url =
          selectedOpp.direct_apply_url && selectedOpp.direct_apply_url.startsWith("http")
            ? selectedOpp.direct_apply_url
            : selectedOpp.source_url;
        if (url && url.startsWith("http")) {
          window.open(url, "_blank", "noopener,noreferrer");
        }
      }
    };

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [groupedItems, selectedOpp, handleAction, referralOpp, trackerOpen, posterOpen]);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Top Header */}
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-md border border-slate-200 bg-slate-900 text-white">
              <Radio className="h-4 w-4" />
            </div>
            <div>
              <div className="flex items-center gap-2.5">
                <h1 className="text-base font-bold tracking-tight text-slate-900">GetHired</h1>
                <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-slate-600">
                  <span
                    className={`h-1.5 w-1.5 rounded-full ${
                      wsConnected || apiOnline ? "bg-emerald-600" : "bg-slate-400"
                    }`}
                  />
                  {wsConnected ? "Live" : apiOnline ? "Synced" : "Offline"}
                </span>
              </div>
              <p className="text-[11px] text-slate-500">
                India + Remote · MCA Final Year
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => loadFeed()}
              title="Refresh feed"
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isRefreshing ? "animate-spin text-slate-900" : ""}`} />
              Refresh
            </button>

            <button
              type="button"
              onClick={async () => {
                if (!alertsEnabled && "Notification" in window) {
                  const perm = await Notification.requestPermission();
                  setAlertsEnabled(perm === "granted");
                } else {
                  setAlertsEnabled(false);
                }
              }}
              className={`inline-flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-xs font-medium transition ${
                alertsEnabled
                  ? "border-slate-900 bg-slate-900 text-white"
                  : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              {alertsEnabled ? <Bell className="h-3.5 w-3.5" /> : <BellOff className="h-3.5 w-3.5" />}
              {alertsEnabled ? "Alerts On" : "Alerts"}
            </button>

            <button
              type="button"
              onClick={() => setPosterOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-50"
            >
              <Camera className="h-3.5 w-3.5" />
              Scan Notice
            </button>

            <button
              type="button"
              onClick={() => setTrackerOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-50"
            >
              <Users className="h-3.5 w-3.5" />
              Referrals
              {pendingFollowups > 0 && (
                <span className="ml-0.5 rounded bg-slate-900 px-1.5 py-0.5 text-[10px] font-semibold text-white">
                  {pendingFollowups}
                </span>
              )}
            </button>
          </div>
        </div>

        {/* 4 Primary Navigation Tabs */}
        <div className="mx-auto flex max-w-7xl gap-1 overflow-x-auto px-4 sm:px-6">
          {TABS.map((tab) => {
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`flex shrink-0 items-center gap-2 border-b-2 px-3.5 py-2.5 text-xs font-semibold transition ${
                  active
                    ? "border-slate-900 text-slate-900"
                    : "border-transparent text-slate-600 hover:text-slate-900"
                }`}
              >
                {tab.icon}
                <span>{tab.label}</span>
                <span className={`rounded-full px-2 py-0.5 text-[11px] ${active ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-600"}`}>
                  {counts[tab.id] ?? 0}
                </span>
              </button>
            );
          })}
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-5 sm:px-6">
        {/* Quick Tech-Stack Filter Pills + Saved Search Presets */}
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            {SKILL_PILLS.map((pill) => {
              const active = skillFilter === pill.value;
              return (
                <button
                  key={pill.label}
                  type="button"
                  onClick={() => setSkillFilter(pill.value)}
                  className={`rounded-md px-3 py-1 text-xs font-medium transition border ${
                    active
                      ? "border-slate-900 bg-slate-900 text-white"
                      : "border-slate-200 bg-white text-slate-700 hover:border-slate-300 hover:bg-slate-100"
                  }`}
                >
                  {pill.label}
                </button>
              );
            })}
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              onClick={() => {
                setActiveTab("INTERNSHIP");
                setLocationScope("REMOTE_ONLY");
                setStipendFilter("ANY_PAID");
                setSortBy("highest_stipend");
              }}
              className="rounded-md border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-100"
            >
              Remote Paid Interns
            </button>
            <button
              type="button"
              onClick={() => {
                setFinalYearOnly(true);
                setSortBy("best_match");
              }}
              className="rounded-md border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-100"
            >
              Best Final-Year Match
            </button>
          </div>
        </div>

        {/* Global Filters Bar */}
        <div className="mb-5 flex flex-wrap items-center gap-2 rounded-lg border border-slate-200 bg-white p-2.5 shadow-xs">
          <div className="relative flex-1 min-w-[180px]">
            <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
            <input
              type="text"
              placeholder="Search role, company, or city..."
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              className="w-full rounded-md border border-slate-200 bg-slate-50 py-1.5 pl-8 pr-3 text-xs text-slate-900 placeholder-slate-400 focus:border-slate-400 focus:bg-white focus:outline-none"
            />
          </div>

          <select
            value={locationScope}
            onChange={(e) => setLocationScope(e.target.value)}
            className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-slate-400 focus:outline-none"
          >
            <option value="ALL_INDIA">All-India + Remote</option>
            <option value="REMOTE_ONLY">Remote Only</option>
            <option value="CITY">Specific City</option>
          </select>

          {locationScope === "CITY" && (
            <input
              type="text"
              placeholder="City"
              value={cityFilter}
              onChange={(e) => setCityFilter(e.target.value)}
              className="w-32 rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs text-slate-900 placeholder-slate-400 focus:border-slate-400 focus:outline-none"
            />
          )}

          <select
            value={stipendFilter}
            onChange={(e) => setStipendFilter(e.target.value)}
            className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-slate-400 focus:outline-none"
          >
            <option value="">All Stipends</option>
            <option value="ANY_PAID">Any Paid Stipend</option>
            <option value="10K_PLUS">₹10,000+ / mo</option>
            <option value="20K_PLUS">₹20,000+ / mo</option>
            <option value="30K_PLUS">₹30,000+ / mo</option>
            <option value="50K_PLUS">₹50,000+ / mo (6+ LPA)</option>
            <option value="NOT_MENTIONED">Not Mentioned</option>
          </select>

          <select
            value={sourceFilter}
            onChange={(e) => setSourceFilter(e.target.value)}
            className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-slate-400 focus:outline-none"
          >
            <option value="">All Sources</option>
            <option value="Greenhouse">Greenhouse</option>
            <option value="Lever">Lever</option>
            <option value="Ashby">Ashby</option>
            <option value="Telegram">Telegram</option>
            <option value="Linkedin">LinkedIn</option>
            <option value="Naukri">Naukri</option>
            <option value="Indeed">Indeed</option>
            <option value="Unstop">Unstop</option>
            <option value="Himalayas">Himalayas</option>
            <option value="RemoteOK">RemoteOK</option>
            <option value="WeWorkRemotely">WeWorkRemotely</option>
            <option value="Jobicy">Jobicy</option>
            <option value="Python.org">Python.org</option>
            <option value="The Muse">The Muse</option>
            <option value="HackerNews">HackerNews</option>
            <option value="DevITjobs">DevITjobs</option>
            <option value="Startup Radar">Startup Radar</option>
            <option value="Wellfound Startup">Wellfound Startup</option>
            <option value="Mass Hiring">Mass Hiring</option>
            <option value="Google Search">Google Search</option>
            <option value="Poster OCR">Poster OCR</option>
          </select>

          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-slate-400 focus:outline-none"
          >
            <option value="newest">Sort: Newest</option>
            <option value="best_match">Sort: Best Match</option>
            <option value="highest_stipend">Sort: Highest Stipend</option>
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-slate-400 focus:outline-none"
          >
            <option value="ACTIVE">Active (7d)</option>
            <option value="SAVED">Saved</option>
            <option value="APPLIED">Applied</option>
            <option value="DISMISSED">Dismissed</option>
          </select>

          <label className="flex cursor-pointer items-center gap-1.5 rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={finalYearOnly}
              onChange={(e) => setFinalYearOnly(e.target.checked)}
              className="accent-slate-900"
            />
            Final Year
          </label>

          <label className="flex cursor-pointer items-center gap-1.5 rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-600">
            <input
              type="checkbox"
              checked={includeArchived}
              onChange={(e) => setIncludeArchived(e.target.checked)}
              className="accent-slate-900"
            />
            &gt;7d
          </label>

          {(searchInput ||
            skillFilter ||
            locationScope !== "ALL_INDIA" ||
            stipendFilter ||
            sourceFilter ||
            finalYearOnly ||
            includeArchived ||
            statusFilter !== "ACTIVE") && (
            <button
              type="button"
              onClick={() => {
                setSearchInput("");
                setSearchQuery("");
                setSkillFilter("");
                setLocationScope("ALL_INDIA");
                setCityFilter("");
                setStipendFilter("");
                setSourceFilter("");
                setFinalYearOnly(false);
                setIncludeArchived(false);
                setStatusFilter("ACTIVE");
              }}
              className="rounded-md border border-slate-300 bg-slate-100 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-200"
            >
              Reset
            </button>
          )}
        </div>

        {/* Buffered New Arrivals Banner */}
        {pendingItems.length > 0 && (
          <div className="mb-4 flex justify-center">
            <button
              type="button"
              onClick={() => {
                setItems((prev) => {
                  const existingIds = new Set(prev.map((x) => x.id));
                  const fresh = pendingItems.filter((x) => !existingIds.has(x.id));
                  return [...fresh, ...prev];
                });
                setPendingItems([]);
              }}
              className="inline-flex items-center gap-2 rounded-full border border-emerald-500/40 bg-emerald-500/15 px-4 py-2 text-xs font-semibold text-emerald-200 shadow-lg transition hover:bg-emerald-500/25"
            >
              <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
              {pendingItems.length} new {pendingItems.length === 1 ? "listing" : "listings"} detected — Click to load
            </button>
          </div>
        )}

        {/* Split-Pane Master-Detail View */}
        {initialLoading ? (
          <div className="grid gap-4 lg:grid-cols-12">
            <div className="space-y-3 lg:col-span-5">
              {[1, 2, 3, 4].map((n) => (
                <div key={n} className="h-32 animate-pulse rounded-2xl border border-slate-800 bg-slate-900/50" />
              ))}
            </div>
            <div className="hidden lg:block lg:col-span-7 h-[520px] animate-pulse rounded-2xl border border-slate-800 bg-slate-900/40" />
          </div>
        ) : groupedItems.length === 0 ? (
          <div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-12 text-center">
            <p className="text-base font-medium text-slate-300">
              No matching opportunities in {TABS.find((t) => t.id === activeTab)?.label}.
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Try clearing filters or toggling &quot;Include &gt;7d&quot;.
            </p>
          </div>
        ) : (
          <div
            className={`grid gap-5 lg:grid-cols-12 transition-opacity duration-150 ${
              isRefreshing ? "opacity-70" : "opacity-100"
            }`}
          >
            {/* Left Pane: Compact Scrollable List */}
            <div className="space-y-2.5 lg:col-span-5">
              <div className="flex items-center justify-between px-1 text-xs text-slate-400">
                <span>
                  Showing {groupedItems.length} grouped roles ({items.length} of {total})
                </span>
                <span className="hidden sm:inline text-slate-500">J/K navigate • S save • X dismiss</span>
              </div>

              {groupedItems.map((opp) => (
                <OpportunityCard
                  key={opp.id}
                  opp={opp}
                  selected={selectedOpp?.id === opp.id}
                  onSelect={() => {
                    setSelectedId(opp.id);
                    if (typeof window !== "undefined" && window.innerWidth < 1024) {
                      setMobileDetailOpen(true);
                    }
                  }}
                />
              ))}

              {items.length < total && (
                <button
                  type="button"
                  onClick={loadMore}
                  disabled={loadingMore}
                  className="mt-2 w-full rounded-xl border border-slate-700 bg-slate-900 py-2.5 text-xs font-semibold text-slate-200 transition hover:bg-slate-800 disabled:opacity-50"
                >
                  {loadingMore ? "Loading..." : `Load More (${total - items.length} remaining)`}
                </button>
              )}
            </div>

            {/* Right Pane: Steady Detail View (Desktop) */}
            <div className="hidden lg:block lg:col-span-7">
              <div className="sticky top-32">
                <OpportunityDetailPane
                  opp={selectedOpp}
                  onAction={handleAction}
                  onOpenReferral={setReferralOpp}
                />
              </div>
            </div>
          </div>
        )}
      </main>

      {/* Mobile Detail Slide-Over */}
      {mobileDetailOpen && selectedOpp && (
        <div className="fixed inset-0 z-40 overflow-y-auto bg-black/80 p-3 backdrop-blur-sm lg:hidden">
          <OpportunityDetailPane
            opp={selectedOpp}
            onAction={handleAction}
            onOpenReferral={setReferralOpp}
            onCloseMobile={() => setMobileDetailOpen(false)}
          />
        </div>
      )}

      <ReferralDrawer
        opp={referralOpp}
        onClose={() => setReferralOpp(null)}
        onSaved={loadFollowupCount}
      />

      <ReferralTrackerModal
        open={trackerOpen}
        onClose={() => setTrackerOpen(false)}
      />

      <PosterUploadModal
        open={posterOpen}
        onClose={() => setPosterOpen(false)}
        onUploaded={() => {
          setActiveTab("WALK_IN");
          loadFeed();
        }}
      />
    </div>
  );
}
