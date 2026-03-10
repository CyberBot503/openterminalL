import { formatNumber } from "../../utils/formatters";

interface Props {
  data: any;
  ticker?: string | null;
}

/** SOVM — Sovereign Debt Monitor */
export default function SovereignDebt({ data }: Props) {
  if (!data) return null;

  const yc = data.yield_curve || {};
  const maturities = data.maturities || [];
  const cpi = data.cpi || [];
  const gdp = data.gdp || [];

  return (
    <div className="p-4 overflow-auto text-xs">
      <div className="text-bb-orange font-bold text-sm mb-3">
        Sovereign Debt Monitor — United States
      </div>

      {/* Yield curve table */}
      <div className="mb-4">
        <div className="text-bb-amber text-[10px] font-bold mb-1 uppercase">US Treasury Yield Curve</div>
        <div className="flex gap-3">
          {maturities.map((mat: string) => (
            <div key={mat} className="bg-bb-bg p-2 rounded text-center min-w-[60px]">
              <div className="text-bb-muted text-[9px] uppercase">{mat}</div>
              <div className="text-bb-amber font-bold text-sm">
                {yc[mat] != null ? `${formatNumber(yc[mat])}%` : "—"}
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        {/* CPI */}
        {cpi.length > 0 && (
          <div>
            <div className="text-bb-amber text-[10px] font-bold mb-1 uppercase">CPI (Recent)</div>
            <table className="bb-table">
              <thead>
                <tr><th>Date</th><th>Value</th></tr>
              </thead>
              <tbody>
                {cpi.map((c: any, i: number) => (
                  <tr key={i}>
                    <td className="text-bb-muted">{c.date || `M${i + 1}`}</td>
                    <td className="font-mono text-right">{formatNumber(c.value || c.cpi)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* GDP */}
        {gdp.length > 0 && (
          <div>
            <div className="text-bb-amber text-[10px] font-bold mb-1 uppercase">GDP (Recent)</div>
            <table className="bb-table">
              <thead>
                <tr><th>Date</th><th>Value</th></tr>
              </thead>
              <tbody>
                {gdp.map((g: any, i: number) => (
                  <tr key={i}>
                    <td className="text-bb-muted">{g.date || `Q${i + 1}`}</td>
                    <td className="font-mono text-right">{formatNumber(g.value || g.gdp)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
