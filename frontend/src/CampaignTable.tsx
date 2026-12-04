import { useState } from "react";

import type { Campaign, Totals } from "./api";
import { formatEuro, formatNumber, formatPercent } from "./format";

// The columns the user can sort by
type SortKey = "name" | "spend" | "impressions" | "clicks" | "ctr" | "conversions" | "conversion_value";

const COLUMNS: { key: SortKey; label: string; numeric: boolean }[] = [
  { key: "name", label: "Campaign", numeric: false },
  { key: "spend", label: "Spend", numeric: true },
  { key: "impressions", label: "Impressions", numeric: true },
  { key: "clicks", label: "Clicks", numeric: true },
  { key: "ctr", label: "CTR", numeric: true },
  { key: "conversions", label: "Conversions", numeric: true },
  { key: "conversion_value", label: "Conv. value", numeric: true },
];

type Props = {
  campaigns: Campaign[];
  totals: Totals;
};

export function CampaignTable({ campaigns, totals }: Props) {
  // Sorting happens here in the browser; the totals do not change with the order.
  const [sortKey, setSortKey] = useState<SortKey>("spend");
  const [descending, setDescending] = useState(true);

  function sortBy(key: SortKey) {
    if (key === sortKey) {
      setDescending(!descending); // second click on the same column flips the order
    } else {
      setSortKey(key);
      setDescending(key !== "name"); // numbers start biggest first, names start at A
    }
  }

  const sorted = [...campaigns].sort((a, b) => {
    const x = a[sortKey];
    const y = b[sortKey];
    // Empty values (null, e.g. no value for leads) always go to the bottom
    if (x === null && y === null) return 0;
    if (x === null) return 1;
    if (y === null) return -1;

    const result = typeof x === "string" ? x.localeCompare(y as string) : x - (y as number);
    return descending ? -result : result;
  });

  return (
    <table className="campaign-table">
      <thead>
        <tr>
          {COLUMNS.map((column) => (
            <th
              key={column.key}
              className={column.numeric ? "numeric" : ""}
              onClick={() => sortBy(column.key)}
            >
              {column.label}
              {column.key === sortKey && <span className="sort-arrow">{descending ? " ↓" : " ↑"}</span>}
            </th>
          ))}
        </tr>
      </thead>

      <tbody>
        {sorted.map((campaign) => (
          // The key is platform + id: the same id could exist on both platforms
          <tr key={`${campaign.platform}-${campaign.campaign_id}`}>
            <td>
              <div className="campaign-name">{campaign.name}</div>
              <div className="campaign-meta">
                <span className={`badge badge-${campaign.platform}`}>{campaign.platform}</span>
                <span className="badge">{campaign.campaign_type}</span>
                <span className={`badge badge-${campaign.status}`}>{campaign.status}</span>
              </div>
            </td>
            <td className="numeric">{formatEuro(campaign.spend)}</td>
            <td className="numeric">{formatNumber(campaign.impressions)}</td>
            <td className="numeric">{formatNumber(campaign.clicks)}</td>
            <td className="numeric">{formatPercent(campaign.ctr)}</td>
            <td className="numeric">{conversionsText(campaign)}</td>
            <td className="numeric">{valueText(campaign)}</td>
          </tr>
        ))}
      </tbody>

      <tfoot>
        <tr>
          <td>Total ({campaigns.length} campaigns)</td>
          <td className="numeric">{formatEuro(totals.spend)}</td>
          <td className="numeric">{formatNumber(totals.impressions)}</td>
          <td className="numeric">{formatNumber(totals.clicks)}</td>
          <td className="numeric">{formatPercent(totals.ctr)}</td>
          <td className="numeric">{formatNumber(totals.conversions)}</td>
          <td className="numeric">{formatEuro(totals.conversion_value)}</td>
        </tr>
      </tfoot>
    </table>
  );
}

// Leads campaigns count leads, sales campaigns count purchases
function conversionsText(campaign: Campaign): string {
  if (campaign.conversions === null) return "—";
  const unit = campaign.campaign_type === "leads" ? " leads" : "";
  return formatNumber(campaign.conversions) + unit;
}

// Leads have no money value: show a dash, not €0
function valueText(campaign: Campaign): string {
  if (campaign.conversion_value === null) return "—";
  return formatEuro(campaign.conversion_value);
}
