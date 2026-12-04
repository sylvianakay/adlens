import { useState } from "react";

import type { Campaign, Totals } from "./api";
import { formatEuro, formatNumber, formatPercent } from "./format";

// The columns the user can sort by
type SortKey = "platform" | "campaign_name" | "campaign_type" | "status" | "spend" | "impressions" | "clicks" | "ctr" | "conversion_value";

const COLUMNS: { key: SortKey; label: string; numeric: boolean }[] = [
  { key: "platform", label: "Platform", numeric: false },
  { key: "campaign_name", label: "Campaign Name", numeric: false },
  { key: "campaign_type", label: "Campaign Type", numeric: false },
  { key: "status", label: "Status", numeric: false },
  { key: "spend", label: "Spend", numeric: true },
  { key: "impressions", label: "Impressions", numeric: true },
  { key: "clicks", label: "Clicks", numeric: true },
  { key: "ctr", label: "CTR", numeric: true },
  { key: "conversion_value", label: "Conv. Value", numeric: true },
];

const PLATFORM_NAMES = { google: "Google", meta: "Meta" };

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
      const column = COLUMNS.find((c) => c.key === key);
      setSortKey(key);
      setDescending(column?.numeric ?? false); // numbers start biggest first, text starts at A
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
    <div className="table-scroll">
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
              <td>{PLATFORM_NAMES[campaign.platform]}</td>
              <td className="campaign-name">{campaign.campaign_name}</td>
              <td>{campaign.campaign_type}</td>
              <td>
                <span className={`badge badge-${campaign.status}`}>{campaign.status}</span>
              </td>
              <td className="numeric">{formatEuro(campaign.spend)}</td>
              <td className="numeric">{formatNumber(campaign.impressions)}</td>
              <td className="numeric">{formatNumber(campaign.clicks)}</td>
              <td className="numeric">{formatPercent(campaign.ctr)}</td>
              <td className="numeric">{valueText(campaign)}</td>
            </tr>
          ))}
        </tbody>

        <tfoot>
          <tr>
            <td colSpan={4}>Total ({campaigns.length} campaigns)</td>
            <td className="numeric">{formatEuro(totals.spend)}</td>
            <td className="numeric">{formatNumber(totals.impressions)}</td>
            <td className="numeric">{formatNumber(totals.clicks)}</td>
            <td className="numeric">{formatPercent(totals.ctr)}</td>
            <td className="numeric">
              {formatEuro(totals.conversion_value)}
              {totals.leads > 0 && <div className="muted-line">+ {formatNumber(totals.leads)} leads</div>}
            </td>
          </tr>
        </tfoot>
      </table>
    </div>
  );
}

// Show the EUR value when the platform reports it, otherwise the number of conversions (leads)
function valueText(campaign: Campaign): string {
  if (campaign.conversion_value !== null) return formatEuro(campaign.conversion_value);
  if (campaign.conversions === null) return "—";
  const unit = campaign.campaign_type === "leads" ? " leads" : " conversions";
  return formatNumber(campaign.conversions) + unit;
}
