import { formatNumber, formatPercent, colorClass } from "../../utils/formatters";

interface Props {
  data: any;
  ticker?: string | null;
}

/** PORT — Portfolio Management with risk metrics */
export default function PortfolioView({ data }: Props) {
  if (!data) return null;

  const holdings = data.holdings || {};
  const perf = data.performance || {};
  const var_data = data.var || {};
  const garch = data.garch || {};

  return (
    <div className="p-4 overflow-auto text-xs">
      <div className="text-bb-orange font-bold text-sm mb-3">Portfolio Analytics</div>

      {/* Performance metrics */}
      <div className="grid grid-cols-5 gap-2 mb-4">
        <MetricCard label="Annual Return" value={`${perf.annual_return}%`} positive={perf.annual_return > 0} />
        <MetricCard label="Volatility" value={`${perf.annual_volatility}%`} />
        <MetricCard label="Sharpe" value={perf.sharpe_ratio?.toFixed(3)} />
        <MetricCard label="Sortino" value={perf.sortino_ratio?.toFixed(3)} />
        <MetricCard label="Max Drawdown" value={`${perf.max_drawdown}%`} positive={false} />
      </div>

      <div className="grid grid-cols-2 gap-4">
        {/* Holdings */}
        <div>
          <div className="text-bb-amber text-[10px] font-bold mb-1 uppercase">Holdings</div>
          <table className="bb-table">
            <thead>
              <tr><th>Ticker</th><th>Weight</th></tr>
            </thead>
            <tbody>
              {Object.values(holdings).map((h: any) => (
                <tr key={h.ticker}>
                  <td className="text-bb-cyan font-bold">{h.ticker}</td>
                  <td className="font-mono text-right">{formatPercent(h.weight)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Value at Risk */}
        <div>
          <div className="text-bb-amber text-[10px] font-bold mb-1 uppercase">Value at Risk (Monte Carlo)</div>
          {var_data.var && Object.entries(var_data.var).map(([level, val]: [string, any]) => (
            <div key={level} className="flex justify-between py-1 border-b border-bb-border/30">
              <span className="text-bb-muted">{level} VaR</span>
              <span className="text-bb-red font-mono">{val.var}%</span>
            </div>
          ))}
          {var_data.simulation_stats && (
            <div className="mt-2 text-[10px] text-bb-muted">
              {var_data.simulation_stats.num_simulations?.toLocaleString()} simulations |{" "}
              {var_data.simulation_stats.horizon_days}d horizon
            </div>
          )}
        </div>
      </div>

      {/* GARCH */}
      {garch.model && (
        <div className="mt-4">
          <div className="text-bb-amber text-[10px] font-bold mb-1 uppercase">
            Volatility Model ({garch.model})
          </div>
          <div className="grid grid-cols-4 gap-2">
            <MetricCard label="Ann. Vol" value={`${garch.annualized_vol}%`} />
            <MetricCard label="Persistence" value={garch.persistence?.toFixed(4)} />
            {garch.params?.alpha && <MetricCard label="Alpha" value={garch.params.alpha.toFixed(4)} />}
            {garch.params?.beta && <MetricCard label="Beta" value={garch.params.beta.toFixed(4)} />}
          </div>
        </div>
      )}
    </div>
  );
}

function MetricCard({ label, value, positive }: { label: string; value: any; positive?: boolean }) {
  return (
    <div className="bg-bb-bg p-2 rounded text-center">
      <div className="text-bb-muted text-[9px] uppercase">{label}</div>
      <div className={`font-bold text-sm ${
        positive === true ? "text-bb-green" : positive === false ? "text-bb-red" : "text-bb-white"
      }`}>
        {value ?? "—"}
      </div>
    </div>
  );
}
