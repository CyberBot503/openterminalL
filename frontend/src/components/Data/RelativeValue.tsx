import { formatNumber, formatCompact } from "../../utils/formatters";

interface Props {
  data: any;
  ticker?: string | null;
}

/** RV — Relative Valuation (peer comparison) */
export default function RelativeValue({ data, ticker }: Props) {
  if (!data) return null;

  const peers = data.peers || [];
  const target = data.target;

  const metrics = [
    { key: "pe_ratio", label: "P/E" },
    { key: "price_to_book", label: "P/B" },
    { key: "ev_to_ebitda", label: "EV/EBITDA" },
    { key: "profit_margin", label: "Margin" },
    { key: "return_on_equity", label: "ROE" },
    { key: "revenue_growth", label: "Rev Growth" },
    { key: "debt_to_equity", label: "D/E" },
    { key: "market_cap", label: "Mkt Cap" },
  ];

  return (
    <div className="p-4 overflow-auto text-xs">
      <div className="text-bb-orange font-bold text-sm mb-3">
        {target || ticker} — Relative Valuation
      </div>

      <div className="overflow-x-auto">
        <table className="bb-table">
          <thead>
            <tr>
              <th>Symbol</th>
              {metrics.map((m) => (
                <th key={m.key}>{m.label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {peers.map((peer: any, i: number) => (
              <tr
                key={i}
                className={peer.symbol === target ? "bg-bb-orange/10" : ""}
              >
                <td className={`font-bold ${peer.symbol === target ? "text-bb-orange" : "text-bb-amber"}`}>
                  {peer.symbol || `Peer ${i + 1}`}
                </td>
                {metrics.map((m) => (
                  <td key={m.key} className="font-mono text-right">
                    {m.key === "market_cap"
                      ? formatCompact(peer[m.key])
                      : formatNumber(peer[m.key])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {peers.length === 0 && (
        <div className="text-bb-muted text-center py-4">
          No peer data available.
        </div>
      )}
    </div>
  );
}
