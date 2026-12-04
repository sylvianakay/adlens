import { useEffect, useState } from "react";

import { fetchCampaigns, fetchInsights, type CampaignReport, type Filters, type Insight } from "./api";
import { CampaignTable } from "./CampaignTable";
import { CreateCampaignsModal } from "./CreateCampaignsModal";
import { formatDate, formatEuro, formatNumber, formatPercent } from "./format";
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
      {/* The top of the page is a board of tiles: title, totals, insight and the main action */}
      <section className="board" aria-label="Summary">
        <div className="tile tile-name">
          <h1>Campaigns</h1>
          {report && (
            <p className="subtitle">
              Google Ads and Meta Ads, last 7 days of data ({formatDate(report.start)} to {formatDate(report.end)}).
              All amounts in EUR. The totals follow the filters.
            </p>
          )}
        </div>

        {report && (
          <>
            <Stat label="Spend" value={formatEuro(report.totals.spend)} />
            <Stat
              label="Conversion value"
              value={formatEuro(report.totals.conversion_value)}
              note={report.totals.leads > 0 ? `+ ${formatNumber(report.totals.leads)} leads` : undefined}
            />
            <Stat label="Clicks" value={formatNumber(report.totals.clicks)} />
            <Stat label="CTR" value={formatPercent(report.totals.ctr)} />
          </>
        )}

        <InsightsPanel insights={insights} />

        <div className="tile tile-action">
          <p>Turn a daily budget into one campaign on Google and one on Meta.</p>
          <button className="primary-button" onClick={() => setModalOpen(true)}>
            + Create Campaigns
          </button>
        </div>
      </section>

      <section className="tile filters" aria-label="Filters">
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

// One number tile on the board: the number first, then what it is (and an optional note)
function Stat({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div className="tile stat">
      <p className="stat-value">{value}</p>
      <p className="stat-label">
        {label}
        {note && ` (${note})`}
      </p>
    </div>
  );
}
