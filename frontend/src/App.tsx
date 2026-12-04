import { useEffect, useState } from "react";

import { fetchCampaigns, fetchInsights, type CampaignReport, type Filters, type Insight } from "./api";
import { CampaignTable } from "./CampaignTable";
import { CreateCampaignsModal } from "./CreateCampaignsModal";
import { formatDate } from "./format";
import { InsightsPanel } from "./InsightsPanel";
import "./App.css";

const NO_FILTERS: Filters = { platform: "", status: "", campaign_type: "" };

export default function App() {
  const [filters, setFilters] = useState<Filters>(NO_FILTERS);
  const [report, setReport] = useState<CampaignReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [insights, setInsights] = useState<Insight[] | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  // Goes up by one after campaigns are created, so the table loads again
  const [reloads, setReloads] = useState(0);

  // Ask the API again every time a filter changes, or after a create
  useEffect(() => {
    fetchCampaigns(filters)
      .then((data) => {
        setReport(data);
        setError(null);
      })
      .catch(() => setError("Could not load campaigns. Is the backend running on port 8000?"));
  }, [filters, reloads]);

  // The insights do not depend on the filters: load them at the start and after a create
  useEffect(() => {
    fetchInsights()
      .then(setInsights)
      .catch(() => setInsights([]));
  }, [reloads]);

  // Change one filter and keep the others
  function setFilter(name: keyof Filters, value: string) {
    setFilters({ ...filters, [name]: value });
  }

  return (
    <main className="page">
      <header className="page-header">
        <div>
          <h1>Campaigns</h1>
          {report && (
            <p className="subtitle">
              {formatDate(report.start)} to {formatDate(report.end)} · last 7 days of data · all amounts in EUR
            </p>
          )}
        </div>
        <button className="primary-button" onClick={() => setModalOpen(true)}>
          + Create Campaigns
        </button>
      </header>

      {insights && <InsightsPanel insights={insights} />}

      <section className="filters">
        <label>
          Platform
          <select value={filters.platform} onChange={(e) => setFilter("platform", e.target.value)}>
            <option value="">All</option>
            <option value="google">Google</option>
            <option value="meta">Meta</option>
          </select>
        </label>
        <label>
          Status
          <select value={filters.status} onChange={(e) => setFilter("status", e.target.value)}>
            <option value="">All</option>
            <option value="active">Active</option>
            <option value="paused">Paused</option>
            <option value="created">Created</option>
            <option value="failed">Failed</option>
          </select>
        </label>
        <label>
          Type
          <select value={filters.campaign_type} onChange={(e) => setFilter("campaign_type", e.target.value)}>
            <option value="">All</option>
            <option value="pmax">PMax</option>
            <option value="search">Search</option>
            <option value="sales">Sales</option>
            <option value="leads">Leads</option>
          </select>
        </label>
      </section>

      {error && <p className="error">{error}</p>}
      {!error && !report && <p className="muted">Loading…</p>}
      {!error && report && <CampaignTable campaigns={report.campaigns} totals={report.totals} />}

      {modalOpen && (
        <CreateCampaignsModal onClose={() => setModalOpen(false)} onCreated={() => setReloads(reloads + 1)} />
      )}
    </main>
  );
}
