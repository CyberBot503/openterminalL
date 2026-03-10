import { formatCurrency, formatDate } from "../../utils/formatters";

interface Props {
  data: any;
  ticker?: string | null;
}

/** EE — Earnings Estimates */
export default function EarningsEstimates({ data, ticker }: Props) {
  if (!data) return null;

  const consensus = data.consensus || [];
  const historical = data.historical || [];

  return (
    <div className="p-4 overflow-auto text-xs">
      <div className="text-bb-orange font-bold text-sm mb-3">
        {ticker} — Earnings Estimates
      </div>

      {/* Consensus */}
      {consensus.length > 0 && (
        <div className="mb-4">
          <div className="text-bb-amber text-[10px] font-bold mb-1 uppercase">Consensus Estimates</div>
          <table className="bb-table">
            <thead>
              <tr>
                <th>Period</th>
                <th>EPS Est.</th>
                <th>Revenue Est.</th>
                <th>Analysts</th>
                <th>High</th>
                <th>Low</th>
              </tr>
            </thead>
            <tbody>
              {consensus.map((c: any, i: number) => (
                <tr key={i}>
                  <td className="text-bb-white">{c.period || c.fiscal_period || "—"}</td>
                  <td className="font-mono">{formatCurrency(c.estimated_eps || c.eps_consensus)}</td>
                  <td className="font-mono">{c.estimated_revenue ? `${(c.estimated_revenue / 1e9).toFixed(2)}B` : "—"}</td>
                  <td className="text-bb-muted">{c.number_of_analysts || c.num_analysts || "—"}</td>
                  <td className="font-mono text-bb-green">{formatCurrency(c.eps_high || c.high)}</td>
                  <td className="font-mono text-bb-red">{formatCurrency(c.eps_low || c.low)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Historical earnings */}
      {historical.length > 0 && (
        <div>
          <div className="text-bb-amber text-[10px] font-bold mb-1 uppercase">Historical</div>
          <table className="bb-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>EPS Actual</th>
                <th>EPS Est.</th>
                <th>Surprise</th>
              </tr>
            </thead>
            <tbody>
              {historical.slice(0, 20).map((h: any, i: number) => {
                const surprise = h.eps_actual && h.eps_estimated
                  ? ((h.eps_actual - h.eps_estimated) / Math.abs(h.eps_estimated) * 100)
                  : null;
                return (
                  <tr key={i}>
                    <td className="text-bb-muted">{formatDate(h.date || h.report_date)}</td>
                    <td className="font-mono">{formatCurrency(h.eps_actual || h.actual_eps)}</td>
                    <td className="font-mono">{formatCurrency(h.eps_estimated || h.estimated_eps)}</td>
                    <td className={`font-mono ${surprise && surprise > 0 ? "text-bb-green" : "text-bb-red"}`}>
                      {surprise != null ? `${surprise > 0 ? "+" : ""}${surprise.toFixed(1)}%` : "—"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
