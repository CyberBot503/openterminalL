import { formatNumber, formatCompact } from "../../utils/formatters";

interface Props {
  data: any;
  ticker?: string | null;
}

/** EQS — Equity Screener */
export default function EquityScreener({ data }: Props) {
  if (!data) return null;

  const results = data.results || [];
  const conditions = data.conditions || [];
  const total = data.total_matches || results.length;

  return (
    <div className="p-4 overflow-auto text-xs">
      <div className="text-bb-orange font-bold text-sm mb-2">Equity Screener</div>

      {/* Active filters */}
      {conditions.length > 0 && (
        <div className="mb-3 flex items-center gap-2 flex-wrap">
          <span className="text-bb-muted text-[10px]">FILTERS:</span>
          {conditions.map((c: any, i: number) => (
            <span key={i} className="bg-bb-bg px-2 py-1 rounded text-bb-cyan text-[10px]">
              {c.field} {c.op} {typeof c.value === "number" ? formatNumber(c.value) : c.value}
            </span>
          ))}
        </div>
      )}

      <div className="text-bb-muted text-[10px] mb-2">
        {total} matches found
        {data.query && <span> for query: <span className="text-bb-amber">{data.query}</span></span>}
      </div>

      {/* Results table */}
      {results.length > 0 && (
        <div className="overflow-x-auto">
          <table className="bb-table">
            <thead>
              <tr>
                <th>Symbol</th>
                <th>P/E</th>
                <th>P/B</th>
                <th>ROE</th>
                <th>Margin</th>
                <th>Mkt Cap</th>
                <th>D/E</th>
                <th>Beta</th>
              </tr>
            </thead>
            <tbody>
              {results.map((r: any, i: number) => (
                <tr key={i}>
                  <td className="text-bb-amber font-bold">{r.symbol || `Stock ${i + 1}`}</td>
                  <td className="font-mono text-right">{formatNumber(r.pe_ratio)}</td>
                  <td className="font-mono text-right">{formatNumber(r.price_to_book)}</td>
                  <td className="font-mono text-right">{formatNumber(r.return_on_equity)}</td>
                  <td className="font-mono text-right">{formatNumber(r.profit_margin)}</td>
                  <td className="font-mono text-right">{formatCompact(r.market_cap)}</td>
                  <td className="font-mono text-right">{formatNumber(r.debt_to_equity)}</td>
                  <td className="font-mono text-right">{formatNumber(r.beta)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Usage hint */}
      {results.length === 0 && (
        <div className="text-bb-muted text-center py-6">
          <div>Enter filter criteria after EQS command.</div>
          <div className="mt-1 text-bb-amber">Example: EQS PE &lt; 15 AND ROE &gt; 20 &lt;GO&gt;</div>
          <div className="mt-2 text-[10px]">
            Available fields: {data.available_fields?.join(", ")}
          </div>
        </div>
      )}
    </div>
  );
}
