import { formatCurrency, formatDate } from "../../utils/formatters";

interface Props {
  data: any;
  ticker?: string | null;
}

/** ANR — Analyst Recommendations & Research */
export default function AnalystRatings({ data, ticker }: Props) {
  if (!data) return null;

  const recs = data.recommendations || [];
  const consensus = data.consensus || [];

  // Tally ratings
  const tally = { buy: 0, hold: 0, sell: 0, strong_buy: 0, strong_sell: 0 };
  recs.forEach((r: any) => {
    const rating = (r.rating || r.recommendation || "").toLowerCase();
    if (rating.includes("strong buy") || rating.includes("outperform")) tally.strong_buy++;
    else if (rating.includes("buy")) tally.buy++;
    else if (rating.includes("sell") && rating.includes("strong")) tally.strong_sell++;
    else if (rating.includes("sell") || rating.includes("underperform")) tally.sell++;
    else tally.hold++;
  });

  const total = Object.values(tally).reduce((a, b) => a + b, 0);
  const score = total > 0
    ? ((tally.strong_buy * 5 + tally.buy * 4 + tally.hold * 3 + tally.sell * 2 + tally.strong_sell * 1) / total)
    : 0;

  return (
    <div className="p-4 overflow-auto text-xs">
      <div className="text-bb-orange font-bold text-sm mb-3">
        {ticker} — Analyst Recommendations
      </div>

      {/* Score and tally */}
      <div className="flex items-center gap-6 mb-4">
        <div className="text-center">
          <div className="text-3xl font-bold text-bb-amber">{score.toFixed(1)}</div>
          <div className="text-bb-muted text-[10px]">/ 5.0</div>
        </div>
        <div className="flex-1">
          <RatingBar label="Strong Buy" count={tally.strong_buy} total={total} color="bg-bb-green" />
          <RatingBar label="Buy" count={tally.buy} total={total} color="bg-green-400" />
          <RatingBar label="Hold" count={tally.hold} total={total} color="bg-bb-amber" />
          <RatingBar label="Sell" count={tally.sell} total={total} color="bg-orange-500" />
          <RatingBar label="Strong Sell" count={tally.strong_sell} total={total} color="bg-bb-red" />
        </div>
      </div>

      {/* Individual recommendations */}
      {recs.length > 0 && (
        <table className="bb-table">
          <thead>
            <tr>
              <th>Firm</th>
              <th>Rating</th>
              <th>Target</th>
              <th>Date</th>
            </tr>
          </thead>
          <tbody>
            {recs.slice(0, 30).map((r: any, i: number) => (
              <tr key={i}>
                <td className="text-bb-white">{r.analyst_name || r.firm || "—"}</td>
                <td>
                  <span className={ratingColor(r.rating || r.recommendation)}>
                    {r.rating || r.recommendation || "—"}
                  </span>
                </td>
                <td className="font-mono">{formatCurrency(r.price_target || r.target_price)}</td>
                <td className="text-bb-muted">{formatDate(r.date || r.published_date)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

function RatingBar({ label, count, total, color }: {
  label: string; count: number; total: number; color: string;
}) {
  const pct = total > 0 ? (count / total) * 100 : 0;
  return (
    <div className="flex items-center gap-2 mb-1">
      <span className="text-bb-muted w-20 text-[10px]">{label}</span>
      <div className="flex-1 h-3 bg-bb-bg rounded overflow-hidden">
        <div className={`h-full ${color} rounded`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-bb-white w-6 text-right text-[10px]">{count}</span>
    </div>
  );
}

function ratingColor(rating: string | undefined): string {
  if (!rating) return "text-bb-white";
  const r = rating.toLowerCase();
  if (r.includes("buy") || r.includes("outperform")) return "text-bb-green";
  if (r.includes("sell") || r.includes("underperform")) return "text-bb-red";
  return "text-bb-amber";
}
