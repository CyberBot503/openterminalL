import { colorClass, formatNumber } from "../../utils/formatters";

interface Props {
  data: any;
  ticker?: string | null;
}

/** IMAP — Sector Heat Map */
export default function HeatMap({ data }: Props) {
  if (!data?.sectors) return null;

  const sectors = data.sectors || [];

  // Find max absolute change for scaling
  const maxChange = Math.max(
    ...sectors.map((s: any) => Math.abs(s.change_percent || 0)),
    1
  );

  return (
    <div className="p-4 h-full">
      <div className="text-bb-orange font-bold text-sm mb-3">
        Intraday Market Map — S&P 500 Sectors
      </div>

      <div className="grid grid-cols-3 gap-2 h-[calc(100%-2rem)]">
        {sectors.map((sector: any) => {
          const change = sector.change_percent || 0;
          const intensity = Math.min(Math.abs(change) / maxChange, 1);
          const bg = change >= 0
            ? `rgba(0, 200, 83, ${0.1 + intensity * 0.5})`
            : `rgba(255, 23, 68, ${0.1 + intensity * 0.5})`;

          return (
            <div
              key={sector.sector}
              className="rounded flex flex-col items-center justify-center p-3 transition-all hover:brightness-125 cursor-pointer"
              style={{ backgroundColor: bg }}
            >
              <div className="text-bb-white font-bold text-xs text-center">
                {sector.sector}
              </div>
              <div className="text-bb-muted text-[10px]">{sector.etf}</div>
              <div className={`text-lg font-bold mt-1 ${colorClass(change)}`}>
                {change > 0 ? "+" : ""}{formatNumber(change)}%
              </div>
              {sector.price && (
                <div className="text-bb-muted text-[10px] mt-1">
                  ${formatNumber(sector.price)}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
