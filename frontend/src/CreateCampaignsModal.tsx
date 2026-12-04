import { useEffect, useRef, useState } from "react";

import { createPlan, launchPlan, type LaunchResult, type MediaPlan, type PlanForm } from "./api";
import { formatEuro } from "./format";

// Same list as SUPPORTED_COUNTRIES in backend/app/planning/schema.py
const COUNTRIES = [
  { code: "GR", name: "Greece" },
  { code: "CY", name: "Cyprus" },
  { code: "DE", name: "Germany" },
  { code: "FR", name: "France" },
  { code: "IT", name: "Italy" },
  { code: "ES", name: "Spain" },
  { code: "NL", name: "Netherlands" },
  { code: "GB", name: "United Kingdom" },
  { code: "US", name: "United States" },
];

// The modal has three steps: fill the form, check the plan, see what was created
type Step = "form" | "preview" | "results";

type Props = {
  onClose: () => void; // close without changes
  onCreated: () => void; // campaigns were sent: reload the table
};

export function CreateCampaignsModal({ onClose, onCreated }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [step, setStep] = useState<Step>("form");
  const [form, setForm] = useState({ objective: "sales", daily_budget: "100", categories: "", country: "GR" });
  const [plan, setPlan] = useState<MediaPlan | null>(null);
  const [results, setResults] = useState<LaunchResult[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // A native <dialog>: it handles focus and the Escape key for us
  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  async function makePlan(event: React.FormEvent) {
    event.preventDefault();
    const request: PlanForm = {
      objective: form.objective as PlanForm["objective"],
      daily_budget: Number(form.daily_budget),
      // "running shoes, sports bags" -> ["running shoes", "sports bags"]
      product_categories: form.categories.split(",").map((c) => c.trim()).filter(Boolean),
      country: form.country,
    };
    await run(async () => {
      setPlan(await createPlan(request));
      setStep("preview");
    });
  }

  async function createAll() {
    if (!plan) return;
    await run(async () => {
      setResults(await launchPlan(plan)); // the backend checks the edited plan again
      setStep("results");
      onCreated();
    });
  }

  // Show "working" while a request runs, and its error message if it fails
  async function run(request: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await request();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  // Change one text of the creative and keep the rest of the plan
  function editCreative(field: "headlines" | "descriptions", index: number, value: string) {
    if (!plan) return;
    const list = [...plan.creative[field]];
    list[index] = value;
    setPlan({ ...plan, creative: { ...plan.creative, [field]: list } });
  }

  return (
    <dialog ref={dialog} className="modal" onClose={onClose}>
      <header className="modal-header">
        <h2>Create Campaigns</h2>
        <button className="close-button" onClick={onClose} aria-label="Close">×</button>
      </header>

      {step === "form" && (
        <form onSubmit={makePlan} className="modal-body">
          <label>
            Objective
            <select value={form.objective} onChange={(e) => setForm({ ...form, objective: e.target.value })}>
              <option value="sales">Sales</option>
              <option value="leads">Leads</option>
            </select>
          </label>
          <label>
            Daily budget (EUR)
            <input type="number" min="1" step="0.01" required value={form.daily_budget}
              onChange={(e) => setForm({ ...form, daily_budget: e.target.value })} />
          </label>
          <label>
            Product categories (comma-separated)
            <input type="text" required placeholder="running shoes, sports bags" value={form.categories}
              onChange={(e) => setForm({ ...form, categories: e.target.value })} />
          </label>
          <label>
            Country
            <select value={form.country} onChange={(e) => setForm({ ...form, country: e.target.value })}>
              {COUNTRIES.map((country) => (
                <option key={country.code} value={country.code}>{country.name} ({country.code})</option>
              ))}
            </select>
          </label>
          {error && <p className="error">{error}</p>}
          <div className="modal-actions">
            <button type="submit" className="primary-button" disabled={busy}>
              {busy ? "Making the plan…" : "Generate plan"}
            </button>
          </div>
        </form>
      )}

      {step === "preview" && plan && (
        <div className="modal-body">
          <div className="split">
            <div><span className="muted">Google</span><strong>{formatEuro(plan.budget_split.google)}/day</strong></div>
            <div><span className="muted">Meta</span><strong>{formatEuro(plan.budget_split.meta)}/day</strong></div>
            <div><span className="muted">Country</span><strong>{plan.geo.join(", ")}</strong></div>
          </div>

          <h3>Headlines (max 30 characters)</h3>
          {plan.creative.headlines.map((headline, i) => (
            <TextField key={i} value={headline} limit={30} onChange={(v) => editCreative("headlines", i, v)} />
          ))}

          <h3>Descriptions (max 90 characters)</h3>
          {plan.creative.descriptions.map((description, i) => (
            <TextField key={i} value={description} limit={90} onChange={(v) => editCreative("descriptions", i, v)} />
          ))}

          <h3>Primary text (Meta)</h3>
          <textarea rows={2} value={plan.creative.primary_text}
            onChange={(e) => setPlan({ ...plan, creative: { ...plan.creative, primary_text: e.target.value } })} />

          <h3>Keywords</h3>
          <p className="muted">{plan.keywords.join(", ")}</p>

          {error && <p className="error">{error}</p>}
          <div className="modal-actions">
            <button className="secondary-button" onClick={() => setStep("form")} disabled={busy}>Back</button>
            <button className="primary-button" onClick={createAll} disabled={busy}>
              {busy ? "Creating…" : "Create All"}
            </button>
          </div>
        </div>
      )}

      {step === "results" && (
        <div className="modal-body">
          {results.map((result) => (
            <div key={result.platform} className={`result result-${result.status}`}>
              <strong>{result.platform === "google" ? "Google" : "Meta"}: {result.status}</strong>
              <span className="muted">{result.error ?? `${result.name} · ${result.campaign_id}`}</span>
            </div>
          ))}
          <p className="muted">The campaigns are now in the table with zero metrics.</p>
          <div className="modal-actions">
            <button className="primary-button" onClick={onClose}>Done</button>
          </div>
        </div>
      )}
    </dialog>
  );
}

// A text input with a live character count
function TextField({ value, limit, onChange }: { value: string; limit: number; onChange: (value: string) => void }) {
  return (
    <div className="text-field">
      <input type="text" value={value} maxLength={limit} onChange={(e) => onChange(e.target.value)} />
      <span className="muted">{value.length}/{limit}</span>
    </div>
  );
}
