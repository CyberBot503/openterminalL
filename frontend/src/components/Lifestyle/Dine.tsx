interface Props {
  data: any;
  ticker?: string | null;
}

/** DINE — Restaurant Reviews */
export default function Dine({ data }: Props) {
  if (!data) return null;

  const restaurants = data.restaurants || [];

  return (
    <div className="p-4 overflow-auto text-xs">
      <div className="text-bb-orange font-bold text-sm mb-3">
        DINE — Restaurant Reviews & Recommendations
      </div>

      <div className="grid grid-cols-1 gap-3">
        {restaurants.map((r: any) => (
          <div
            key={r.id}
            className="bg-bb-bg p-3 rounded border border-bb-border/50 hover:border-bb-orange/30 transition"
          >
            <div className="flex justify-between items-start">
              <div>
                <div className="text-bb-amber font-bold text-sm">{r.name}</div>
                <div className="text-bb-muted text-[10px]">
                  {r.city} | {r.cuisine} | {r.price_range}
                </div>
              </div>
              <div className="flex items-center gap-1">
                <span className="text-bb-yellow text-lg font-bold">{r.rating}</span>
                <span className="text-bb-muted text-[10px]">/5</span>
              </div>
            </div>
            {r.review && (
              <div className="text-bb-white/70 mt-2 text-[11px] italic">
                "{r.review}"
              </div>
            )}
            <div className="text-bb-muted text-[9px] mt-1">
              — {r.submitted_by} | {r.created_at}
            </div>
          </div>
        ))}
      </div>

      <div className="mt-4 text-bb-muted text-[10px] text-center">
        Submit reviews via API: POST /api/dine
      </div>
    </div>
  );
}
