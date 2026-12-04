// Talks to the FastAPI backend. The shapes below match what GET /campaigns returns.

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export type Campaign = {
  platform: "google" | "meta";
  campaign_id: string; // text: Meta IDs are too long for JavaScript numbers
  campaign_name: string;
  campaign_type: "pmax" | "search" | "sales" | "leads";
  status: "active" | "paused" | "created" | "failed"; // created/failed: made with Create Campaigns
  spend: number; // EUR
  impressions: number;
  clicks: number;
  ctr: number; // a fraction: 0.0204 means 2.04%
  conversions: number | null; // null means not reported
  conversion_value: number | null; // EUR; null for leads campaigns
  currency: "EUR";
};

export type Totals = {
  spend: number;
  impressions: number;
  clicks: number;
  ctr: number;
  conversions: number;
  conversion_value: number;
  leads: number; // leads have no EUR value, so they are counted apart
};

export type CampaignReport = {
  start: string;
  end: string;
  campaigns: Campaign[];
  totals: Totals;
};

// Empty string means "no filter"
export type Filters = {
  platform: string;
  status: string;
  campaign_type: string;
};

export async function fetchCampaigns(filters: Filters): Promise<CampaignReport> {
  // Send only the filters that are set, e.g. /campaigns?platform=google
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value) params.set(key, value);
  }

  const response = await fetch(`${API_URL}/campaigns?${params}`);
  if (!response.ok) {
    throw new Error(`The API answered ${response.status}`);
  }
  return response.json();
}

// --- Create Campaigns ---

export type PlanForm = {
  objective: "sales" | "leads";
  daily_budget: number;
  product_categories: string[];
  country: string;
};

export type MediaPlan = {
  objective: "sales" | "leads";
  daily_budget: number;
  geo: string[];
  product_categories: string[];
  budget_split: { google: number; meta: number }; // EUR, not percentages
  creative: { headlines: string[]; descriptions: string[]; primary_text: string };
  keywords: string[];
};

export type LaunchResult = {
  platform: "google" | "meta";
  status: "created" | "failed";
  campaign_id: string;
  name: string;
  error: string | null;
};

// POST /plans: the form becomes a media plan
export function createPlan(form: PlanForm): Promise<MediaPlan> {
  return postJson("/plans", form);
}

// POST /plans/launch: the (maybe edited) plan is created on both platforms
export function launchPlan(plan: MediaPlan): Promise<LaunchResult[]> {
  return postJson("/plans/launch", plan);
}

async function postJson<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(errorText(data));
  }
  return data;
}

// FastAPI sends errors as {"detail": ...}: our own messages are strings,
// its field checks are objects like {"loc": ["body", "daily_budget"], "msg": "..."}
function errorText(data: { detail?: unknown }): string {
  if (!Array.isArray(data.detail)) return "Something went wrong. Please try again.";
  return data.detail
    .map((d) => (typeof d === "string" ? d : `${d.loc.slice(1).join(" ")}: ${d.msg}`))
    .join(" · ");
}

// --- Insights ---

export type Insight = {
  campaign_id: string;
  platform: "google" | "meta";
  campaign_name: string;
  issue: string;
  suggestion: string;
  reason: string;
};

// GET /insights: always over all campaigns, the last 7 days of data
export async function fetchInsights(): Promise<Insight[]> {
  const response = await fetch(`${API_URL}/insights`);
  if (!response.ok) {
    throw new Error(`The API answered ${response.status}`);
  }
  return response.json();
}
