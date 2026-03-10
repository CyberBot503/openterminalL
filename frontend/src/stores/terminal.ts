import { create } from "zustand";

export interface PanelState {
  id: number;
  command: string;
  ticker: string | null;
  view: string;
  data: any;
  loading: boolean;
  error: string | null;
}

interface TerminalState {
  // 4 Bloomberg panels
  panels: PanelState[];
  activePanel: number;

  // Command
  commandHistory: string[];
  historyIndex: number;

  // UI
  showKeyboard: boolean;
  assetClass: string | null; // active yellow key context

  // Actions
  setActivePanel: (id: number) => void;
  executeCommand: (input: string) => Promise<void>;
  setPanelData: (panelId: number, data: Partial<PanelState>) => void;
  toggleKeyboard: () => void;
  setAssetClass: (cls: string | null) => void;
  navigateHistory: (direction: "up" | "down") => string;
}

const DEFAULT_PANELS: PanelState[] = [
  { id: 0, command: "", ticker: null, view: "Help", data: null, loading: false, error: null },
  { id: 1, command: "", ticker: null, view: "empty", data: null, loading: false, error: null },
  { id: 2, command: "", ticker: null, view: "empty", data: null, loading: false, error: null },
  { id: 3, command: "", ticker: null, view: "empty", data: null, loading: false, error: null },
];

export const useTerminalStore = create<TerminalState>((set, get) => ({
  panels: DEFAULT_PANELS,
  activePanel: 0,
  commandHistory: [],
  historyIndex: -1,
  showKeyboard: false,
  assetClass: null,

  setActivePanel: (id) => set({ activePanel: id }),

  executeCommand: async (input: string) => {
    const { activePanel, commandHistory } = get();

    // Add to history
    const newHistory = [input, ...commandHistory].slice(0, 100);
    set({ commandHistory: newHistory, historyIndex: -1 });

    // Set loading state
    set((state) => ({
      panels: state.panels.map((p) =>
        p.id === activePanel ? { ...p, loading: true, error: null } : p
      ),
    }));

    try {
      const resp = await fetch("/api/command", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ input }),
      });

      const result = await resp.json();

      if (!resp.ok) {
        throw new Error(result.detail || "Command failed");
      }

      set((state) => ({
        panels: state.panels.map((p) =>
          p.id === activePanel
            ? {
                ...p,
                command: result.command,
                ticker: result.ticker,
                view: result.view,
                data: result.data,
                loading: false,
                error: result.error,
              }
            : p
        ),
      }));
    } catch (err: any) {
      set((state) => ({
        panels: state.panels.map((p) =>
          p.id === activePanel
            ? { ...p, loading: false, error: err.message }
            : p
        ),
      }));
    }
  },

  setPanelData: (panelId, data) =>
    set((state) => ({
      panels: state.panels.map((p) =>
        p.id === panelId ? { ...p, ...data } : p
      ),
    })),

  toggleKeyboard: () => set((s) => ({ showKeyboard: !s.showKeyboard })),

  setAssetClass: (cls) => set({ assetClass: cls }),

  navigateHistory: (direction) => {
    const { commandHistory, historyIndex } = get();
    let newIndex = historyIndex;

    if (direction === "up") {
      newIndex = Math.min(historyIndex + 1, commandHistory.length - 1);
    } else {
      newIndex = Math.max(historyIndex - 1, -1);
    }

    set({ historyIndex: newIndex });
    return newIndex >= 0 ? commandHistory[newIndex] : "";
  },
}));
