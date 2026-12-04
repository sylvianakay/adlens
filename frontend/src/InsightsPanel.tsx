import type { Insight } from "./api";

// Problems the backend found in the last 7 days: one light tile on the board.
// insights is null while they are still loading.
export function InsightsPanel({ insights }: { insights: Insight[] | null }) {
  return (
    // aria-labelledby: screen readers announce this section by its heading
    <section className="tile tile-insight" aria-labelledby="insights-title">
      <h2 id="insights-title">Insights</h2>
      {insights === null && <p>Checking the last 7 days…</p>}
      {insights?.length === 0 && <p>No problems found in the last 7 days.</p>}
      {insights && insights.length > 0 && (
        <ul>
          {insights.map((insight) => (
            <li key={`${insight.platform}-${insight.campaign_id}`} className="insight">
              <p className="insight-issue">{insight.issue}</p>
              <p>{insight.reason}</p>
              <p>Suggestion: {insight.suggestion}</p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
