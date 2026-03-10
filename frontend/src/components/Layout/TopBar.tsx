import { useMarketStore } from "../../stores/market";
import { useTerminalStore } from "../../stores/terminal";
import { formatNumber, colorClass } from "../../utils/formatters";

/**
 * Top ticker bar — shows live market prices scrolling across the top,
 * connection status, and active asset class context.
 */
export default function TopBar() {
  const tickers = useMarketStore((s) => s.tickers);
  const connected = useMarketStore((s) => s.connected);
  const assetClass = useTerminalStore((s) => s.assetClass);

  return (
    <div className="h-8 bg-bb-bg border-b border-bb-border flex items-center px-3 gap-4 text-xs shrink-0">
      {/* Logo */}
      <span className="text-bb-orange font-bold tracking-wider mr-2">
        OPENTERMINAL
      </span>

      {/* Connection indicator */}
      <span className={`w-2 h-2 rounded-full ${connected ? "bg-bb-green" : "bg-bb-red"}`} />

      {/* Active asset class */}
      {assetClass && (
        <span className="key-yellow text-[10px]">{assetClass}</span>
      )}

      {/* Ticker tape */}
      <div className="flex-1 flex items-center gap-6 overflow-hidden">
        {tickers.map((t) => (
          <div key={t.ticker} className="flex items-center gap-2 whitespace-nowrap">
            <span className="text-bb-amber font-semibold">{t.ticker}</span>
            <span className="text-bb-white">{formatNumber(t.price)}</span>
            <span className={colorClass(t.change_percent)}>
              {t.change_percent != null
                ? `${t.change_percent > 0 ? "+" : ""}${formatNumber(t.change_percent)}%`
                : ""}
            </span>
          </div>
        ))}
        {tickers.length === 0 && (
          <span className="text-bb-muted">
            Connecting to market data...
          </span>
        )}
      </div>

      {/* Time */}
      <span className="text-bb-muted">
        {new Date().toLocaleTimeString("en-US", { hour12: false })}
      </span>
    </div>
  );
}
