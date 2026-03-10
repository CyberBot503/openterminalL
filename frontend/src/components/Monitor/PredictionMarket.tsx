interface Props {
  data: any;
  ticker?: string | null;
}

/** WSL PREDICT — Prediction Markets */
export default function PredictionMarket({ data }: Props) {
  if (!data) return null;

  const events = data.events || [];

  return (
    <div className="p-4 overflow-auto text-xs">
      <div className="text-bb-orange font-bold text-sm mb-3">
        WSL PREDICT — Prediction Markets
      </div>

      <div className="space-y-2">
        {events.map((event: any, i: number) => (
          <div key={i} className="bg-bb-bg p-3 rounded border border-bb-border/50">
            <div className="flex justify-between items-start">
              <div className="flex-1">
                <div className="text-bb-white font-semibold text-sm">{event.title}</div>
                <div className="text-bb-muted text-[10px] mt-1">
                  {event.source} {event.category && `| ${event.category}`}
                  {event.end_date && ` | Ends: ${event.end_date}`}
                </div>
              </div>
              {event.volume > 0 && (
                <div className="text-bb-muted text-[10px]">
                  Vol: ${(event.volume / 1000).toFixed(1)}K
                </div>
              )}
            </div>

            {/* Probability bars */}
            {Array.isArray(event.probability) && event.probability.length > 0 && (
              <div className="mt-2 space-y-1">
                {event.probability.map((prob: any, j: number) => {
                  const pct = typeof prob === "number" ? prob * 100 : parseFloat(prob) * 100;
                  return (
                    <div key={j} className="flex items-center gap-2">
                      <div className="flex-1 h-4 bg-bb-panel rounded overflow-hidden">
                        <div
                          className="h-full bg-bb-blue rounded"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                      <span className="text-bb-amber font-mono w-12 text-right">
                        {pct.toFixed(1)}%
                      </span>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        ))}

        {events.length === 0 && (
          <div className="text-bb-muted text-center py-6">
            No prediction market data available. Configure API keys for live data.
          </div>
        )}
      </div>
    </div>
  );
}
