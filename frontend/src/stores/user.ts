import { create } from "zustand";

interface UserState {
  userId: string;
  theme: "dark" | "classic"; // dark = standard Bloomberg, classic = blue tint
  panelLayout: string; // "2x2" | "1x1" | "1x2" | "3+1"
  setTheme: (theme: "dark" | "classic") => void;
  setPanelLayout: (layout: string) => void;
}

export const useUserStore = create<UserState>((set) => ({
  userId: "default",
  theme: "dark",
  panelLayout: "2x2",
  setTheme: (theme) => set({ theme }),
  setPanelLayout: (layout) => set({ panelLayout: layout }),
}));
