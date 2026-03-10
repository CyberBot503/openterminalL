import { formatNumber, colorClass } from "../../utils/formatters";

interface Props {
  data: any;
  ticker?: string | null;
}

/** GMM — Global Market Monitor */
export default function GlobalMarket({ data }: Props) {
  if (!data) return null;

  const categories = [
    { key: "equities", label: "EQUITIES", icon: "EQUITY" },
    { key: "currencies", label: "CURRENCIES", icon: "CURNCY" },
    { key: "commodities", label: "COMMODITIES", icon: "CMDTY" },
    { key: "bonds", label: "BONDS", icon: "GOVT" },
    { key: "crypto", label: "CRYPTO", icon: "" },
  ];

  return (
    <div className="p-4 overflow-auto text-xs">
      <div className="text-bb-orange font-bold text-sm mb-3">
        Global Market Monitor
      </div>

      <div className="space-y-4">
        {categories.map(({ key, label, icon }) => {
          const items = data[key] || [];
          if (items.length === 0) return null;

          return (
            <div key={key}>
              <div className="flex items-center gap-2 mb-1">
                <span className="text-bb-amber text-[10px] font-bold uppercase">{label}</span>
                {icon && <span className="key-yellow text-[8px]">{icon}</span>}
              </div>
              <table className="bb-table">
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Symbol</th>
                    <th className="text-right">Price</th>
                    <th className="text-right">Change</th>
                    <th className="text-right">Change %</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((item: any, i: number) => (
                    <tr key={i}>
                      <td className="text-bb-white">{item.name}</td>
                      <td className="text-bb-cyan">{item.symbol}</td>
                      <td className="font-mono text-right">
                        {item.price != null ? formatNumber(item.price) : "—"}
                      </td>
                      <td className={`font-mono text-right ${colorClass(item.change)}`}>
                        {item.change != null ? formatNumber(item.change) : "—"}
                      </td>
                      <td className={`font-mono text-right font-bold ${colorClass(item.change_percent)}`}>
                        {item.change_percent != null
                          ? `${item.change_percent > 0 ? "+" : ""}${formatNumber(item.change_percent)}%`
                          : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          );
        })}
      </div>
    </div>
  );
}
