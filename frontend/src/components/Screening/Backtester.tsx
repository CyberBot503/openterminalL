import { formatNumber, colorClass } from "../../utils/formatters";

interface Props {
  data: any;
  ticker?: string | null;
}

/** BTST — Backtesting results */
export default function Backtester({ data }: Props) {
  if (!data) return null;

  const perf = data.performance || {};
  const trades = data.trades || [];
  const opt = data.optimization || {};

  return (
    <div className="p-4 overflow-auto text-xs">
      <div className="text-bb-orange font-bold text-sm mb-1">
        {data.ticker} — Backtest: {data.strategy}
      </div>
      <div className="text-bb-muted text-[10px] mb-3">
        Optimized params: Fast={data.optimized_params?.fast_period}, Slow={data.optimized_params?.slow_period}
        {opt.best_fitness && ` | Best Sharpe: ${opt.best_fitness}`}
      </div>

      {/* Performance grid */}
      <div className="grid grid-cols-4 gap-2 mb-4">
        <StatBox label="Total Return" value={`${perf.total_return}%`} positive={perf.total_return > 0} />
        <StatBox label="Annual Return" value={`${perf.annual_return}%`} positive={perf.annual_return > 0} />
        <StatBox label="Sharpe" value={perf.sharpe_ratio} />
        <StatBox label="Win Rate" value={`${perf.win_rate}%`} />
        <StatBox label="Volatility" value={`${perf.annual_volatility}%`} />
        <StatBox label="Max DD" value={`${perf.max_drawdown}%`} positive={false} />
        <StatBox label="Trades" value={perf.num_trades} />
        <StatBox label="GA Gens" value={opt.generations?.length || 0} />
      </div>

      {/* Trade log */}
      {trades.length > 0 && (
        <div>
          <div className="text-bb-amber text-[10px] font-bold mb-1 uppercase">Trade Log</div>
          <div className="max-h-48 overflow-y-auto">
            <table className="bb-table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Entry</th>
                  <th>Exit</th>
                  <th>P&L</th>
                </tr>
              </thead>
              <tbody>
                {trades.map((t: any, i: number) => (
                  <tr key={i}>
                    <td className="text-bb-muted">{i + 1}</td>
                    <td className="font-mono">${formatNumber(t.entry_price)}</td>
                    <td className="font-mono">${formatNumber(t.exit_price)}</td>
                    <td className={`font-mono font-bold ${colorClass(t.pnl_pct)}`}>
                      {t.pnl_pct > 0 ? "+" : ""}{formatNumber(t.pnl_pct)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

function StatBox({ label, value, positive }: { label: string; value: any; positive?: boolean }) {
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
