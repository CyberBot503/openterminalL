import { useEffect } from "react";
import { useMarketStore } from "../stores/market";

/**
 * Hook for consuming real-time market data via WebSocket.
 */
export function useWebSocket() {
  const tickers = useMarketStore((s) => s.tickers);
  const connected = useMarketStore((s) => s.connected);

  return { tickers, connected };
}
