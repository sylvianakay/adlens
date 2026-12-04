import type { Insight } from "./api";

// Problems the backend found in the last 7 days, shown above the table
export function InsightsPanel({ insights }: { insights: Insight[] }) {
  if (insights.length === 0) {
    return <p className="muted">No problems found in the last 7 days.</p>;
  }

  return (
    <section className="insights">
      {insights.map((insight) => (
        <article key={`${insight.platform}-${insight.campaign_id}`} className="insight">
          <div className="insight-issue">{insight.issue}</div>
          <div className="insight-suggestion">{insight.suggestion}</div>
          <div className="muted-line">{insight.reason}</div>
        </article>
      ))}
    </section>
  );
}
