// Talks to the FastAPI backend. The shapes below match what GET /campaigns returns.

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export type Campaign = {
  platform: "google" | "meta";
  campaign_id: string; // text: Meta IDs are too long for JavaScript numbers
  name: string;
  campaign_type: "pmax" | "search" | "sales" | "leads";
  status: "active" | "paused" | "created" | "failed"; // created/failed: made with Create Campaigns
  spend: number; // EUR
  impressions: number;
  clicks: number;
  ctr: number; // a fraction: 0.0204 means 2.04%
  conversions: number | null; // null means not reported
  conversion_value: number | null; // EUR; null for leads campaigns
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
