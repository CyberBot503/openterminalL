import { formatNumber } from "../../utils/formatters";

interface Props {
  data: any;
  ticker?: string | null;
}

/** CRPR — Credit Ratings */
export default function CreditRatings({ data, ticker }: Props) {
  if (!data) return null;

  const profile = data.profile || {};
  const cm = data.credit_metrics || {};
  const ratios = data.ratios_history || [];

  return (
    <div className="p-4 overflow-auto text-xs">
      <div className="text-bb-orange font-bold text-sm mb-3">
        {data.ticker || ticker} — Credit Risk Profile
      </div>

      {/* Key credit metrics */}
      <div className="grid grid-cols-3 gap-3 mb-4">
        <CreditMetric label="Debt/Equity" value={cm.debt_to_equity} threshold={2.0} />
        <CreditMetric label="Interest Coverage" value={cm.interest_coverage} threshold={3.0} inverted />
        <CreditMetric label="Current Ratio" value={cm.current_ratio} threshold={1.0} inverted />
        <CreditMetric label="Quick Ratio" value={cm.quick_ratio} threshold={0.8} inverted />
        <CreditMetric label="Debt/Assets" value={cm.debt_to_assets} threshold={0.6} />
      </div>

      {/* Historical ratios */}
      {ratios.length > 0 && (
        <div>
          <div className="text-bb-amber text-[10px] font-bold mb-1 uppercase">Historical Ratios</div>
          <table className="bb-table">
            <thead>
              <tr>
                <th>Period</th>
                <th>D/E</th>
                <th>Int Coverage</th>
                <th>Current</th>
                <th>Quick</th>
              </tr>
            </thead>
            <tbody>
              {ratios.slice(0, 10).map((r: any, i: number) => (
                <tr key={i}>
                  <td className="text-bb-muted">{r.period || r.fiscal_year || `Y${i + 1}`}</td>
                  <td className="font-mono text-right">{formatNumber(r.debt_to_equity)}</td>
                  <td className="font-mono text-right">{formatNumber(r.interest_coverage)}</td>
                  <td className="font-mono text-right">{formatNumber(r.current_ratio)}</td>
                  <td className="font-mono text-right">{formatNumber(r.quick_ratio)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function CreditMetric({ label, value, threshold, inverted = false }: {
  label: string; value: number | undefined; threshold: number; inverted?: boolean;
}) {
  const isHealthy = value != null
    ? (inverted ? value >= threshold : value <= threshold)
    : null;

  return (
    <div className="bg-bb-bg p-2 rounded">
      <div className="text-bb-muted text-[9px] uppercase">{label}</div>
      <div className={`font-bold text-lg ${
        isHealthy === null ? "text-bb-muted" : isHealthy ? "text-bb-green" : "text-bb-red"
      }`}>
        {value != null ? value.toFixed(2) : "—"}
      </div>
    </div>
  );
}
