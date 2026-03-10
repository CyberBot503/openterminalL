import { formatCompact } from "../../utils/formatters";

interface Props {
  data: any;
  ticker?: string | null;
}

/** FA — Financial Analysis (income, balance, cash flow, ratios) */
export default function FinancialStatements({ data, ticker }: Props) {
  if (!data) return null;

  const tabs = [
    { label: "Income Statement", key: "income_statement" },
    { label: "Balance Sheet", key: "balance_sheet" },
    { label: "Cash Flow", key: "cash_flow" },
    { label: "Ratios", key: "ratios" },
  ];

  return (
    <div className="p-3 overflow-auto text-xs">
      <div className="text-bb-orange font-bold text-sm mb-3">
        {ticker} — Financial Analysis
      </div>

      {tabs.map(({ label, key }) => {
        const rows = data[key] || [];
        if (rows.length === 0) return null;

        // Get column keys from first row, excluding metadata
        const excluded = new Set(["index", "symbol", "cik", "filing_date", "accepted_date", "period"]);
        const cols = Object.keys(rows[0]).filter(
          (k) => !excluded.has(k) && rows[0][k] != null
        );

        return (
          <div key={key} className="mb-4">
            <div className="text-bb-amber text-[10px] font-bold mb-1 uppercase">{label}</div>
            <div className="overflow-x-auto">
              <table className="bb-table">
                <thead>
                  <tr>
                    <th>Metric</th>
                    {rows.map((_: any, i: number) => (
                      <th key={i}>{rows[i].period || rows[i].fiscal_year || `Y${i + 1}`}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {cols.slice(0, 20).map((col) => (
                    <tr key={col}>
                      <td className="text-bb-muted whitespace-nowrap">
                        {col.replace(/_/g, " ")}
                      </td>
                      {rows.map((row: any, i: number) => (
                        <td key={i} className="text-right font-mono">
                          {typeof row[col] === "number"
                            ? formatCompact(row[col])
                            : row[col] || "—"}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        );
      })}
    </div>
  );
}
