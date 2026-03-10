import { formatCurrency } from "../../utils/formatters";

interface Props {
  data: any;
  ticker?: string | null;
}

/** POSH — Classifieds Marketplace */
export default function Posh({ data }: Props) {
  if (!data) return null;

  const listings = data.listings || [];
  const categories = data.categories || [];

  return (
    <div className="p-4 overflow-auto text-xs">
      <div className="text-bb-orange font-bold text-sm mb-1">
        POSH — Marketplace
      </div>
      <div className="text-bb-muted text-[10px] mb-3">
        {data.total || listings.length} listings
        {data.active_filter && ` in "${data.active_filter}"`}
      </div>

      {/* Category pills */}
      <div className="flex flex-wrap gap-1 mb-3">
        {categories.map((cat: string) => (
          <span
            key={cat}
            className={`px-2 py-0.5 rounded text-[10px] cursor-pointer transition ${
              data.active_filter === cat
                ? "bg-bb-orange text-black"
                : "bg-bb-bg text-bb-muted hover:text-bb-white"
            }`}
          >
            {cat}
          </span>
        ))}
      </div>

      {/* Listings grid */}
      <div className="grid grid-cols-1 gap-2">
        {listings.map((l: any) => (
          <div
            key={l.id}
            className="bg-bb-bg p-3 rounded border border-bb-border/50 hover:border-bb-amber/30 transition"
          >
            <div className="flex justify-between items-start">
              <div className="flex-1">
                <div className="text-bb-white font-bold">{l.title}</div>
                <div className="text-bb-white/60 text-[11px] mt-1">{l.description}</div>
                <div className="flex items-center gap-3 mt-2 text-[10px] text-bb-muted">
                  <span className="bg-bb-panel px-2 py-0.5 rounded">{l.category}</span>
                  <span>{l.location}</span>
                  <span>— {l.seller}</span>
                </div>
              </div>
              <div className="text-bb-green font-bold text-lg ml-4">
                {formatCurrency(l.price, 0)}
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="mt-4 text-bb-muted text-[10px] text-center">
        Post listings via API: POST /api/posh
      </div>
    </div>
  );
}
