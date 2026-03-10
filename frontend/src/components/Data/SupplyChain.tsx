import { formatCompact } from "../../utils/formatters";

interface Props {
  data: any;
  ticker?: string | null;
}

/** SPLC — Supply Chain Analysis */
export default function SupplyChain({ data, ticker }: Props) {
  if (!data) return null;

  const geo = data.geographic_revenue || [];
  const products = data.product_segments || [];
  const competitors = data.competitors || [];

  return (
    <div className="p-4 overflow-auto text-xs">
      <div className="text-bb-orange font-bold text-sm mb-3">
        {data.ticker || ticker} — Supply Chain Analysis
      </div>

      <div className="grid grid-cols-2 gap-4">
        {/* Geographic Revenue */}
        <div>
          <div className="text-bb-amber text-[10px] font-bold mb-1 uppercase">Geographic Revenue</div>
          {geo.length > 0 ? (
            <table className="bb-table">
              <thead>
                <tr><th>Region</th><th>Revenue</th></tr>
              </thead>
              <tbody>
                {geo.map((g: any, i: number) => (
                  <tr key={i}>
                    <td className="text-bb-white">{g.region || g.geographic_segment || `Region ${i + 1}`}</td>
                    <td className="font-mono text-right">{formatCompact(g.revenue || g.value)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <div className="text-bb-muted">No geographic data available.</div>
          )}
        </div>

        {/* Product Segments */}
        <div>
          <div className="text-bb-amber text-[10px] font-bold mb-1 uppercase">Product Segments</div>
          {products.length > 0 ? (
            <table className="bb-table">
              <thead>
                <tr><th>Segment</th><th>Revenue</th></tr>
              </thead>
              <tbody>
                {products.map((p: any, i: number) => (
                  <tr key={i}>
                    <td className="text-bb-white">{p.segment || p.product_segment || `Segment ${i + 1}`}</td>
                    <td className="font-mono text-right">{formatCompact(p.revenue || p.value)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <div className="text-bb-muted">No segment data available.</div>
          )}
        </div>
      </div>

      {/* Competitors */}
      {competitors.length > 0 && (
        <div className="mt-4">
          <div className="text-bb-amber text-[10px] font-bold mb-1 uppercase">Competitors / Peers</div>
          <div className="flex flex-wrap gap-2">
            {competitors.map((c: any, i: number) => (
              <span key={i} className="bg-bb-bg px-2 py-1 rounded text-bb-cyan">
                {c.symbol || c}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
