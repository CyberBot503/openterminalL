import { create } from "zustand";

interface TickerUpdate {
  ticker: string;
  price: number | null;
  change: number | null;
  change_percent: number | null;
  volume: number | null;
}

interface MarketState {
  tickers: TickerUpdate[];
  connected: boolean;
  ws: WebSocket | null;
  connect: () => void;
  disconnect: () => void;
}

export const useMarketStore = create<MarketState>((set, get) => ({
  tickers: [],
  connected: false,
  ws: null,

  connect: () => {
    const { ws } = get();
    if (ws) return;

    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const socket = new WebSocket(`${protocol}//${window.location.host}/ws/live`);

    socket.onopen = () => {
      set({ connected: true, ws: socket });
    };

    socket.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.type === "ticker_update") {
          set({ tickers: msg.data });
        }
      } catch {
        // ignore parse errors
      }
    };

    socket.onclose = () => {
      set({ connected: false, ws: null });
      // Reconnect after 5 seconds
      setTimeout(() => get().connect(), 5000);
    };

    socket.onerror = () => {
      socket.close();
    };
  },

  disconnect: () => {
    const { ws } = get();
    if (ws) {
      ws.close();
      set({ ws: null, connected: false });
    }
  },
}));
