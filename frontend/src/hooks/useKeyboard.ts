import { useEffect } from "react";
import { useTerminalStore } from "../stores/terminal";

/**
 * Bloomberg keyboard shortcut handler.
 *
 * Maps F-keys and keyboard shortcuts to Bloomberg functions:
 * - F1: HELP
 * - F5: GOVT
 * - F6: CORP
 * - F7: EQUITY
 * - F8: CMDTY
 * - F9: INDEX
 * - F10: CURNCY
 * - Escape: CANCEL
 * - Ctrl+1-4: Switch panels
 */
export function useKeyboard() {
  const setAssetClass = useTerminalStore((s) => s.setAssetClass);
  const setActivePanel = useTerminalStore((s) => s.setActivePanel);
  const toggleKeyboard = useTerminalStore((s) => s.toggleKeyboard);

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      // Yellow keys (asset class selectors)
      const yellowKeys: Record<string, string> = {
        F5: "GOVT",
        F6: "CORP",
        F7: "EQUITY",
        F8: "CMDTY",
        F9: "INDEX",
        F10: "CURNCY",
      };

      if (yellowKeys[e.key]) {
        e.preventDefault();
        setAssetClass(yellowKeys[e.key]);
        return;
      }

      // F1 = toggle keyboard overlay
      if (e.key === "F1") {
        e.preventDefault();
        toggleKeyboard();
        return;
      }

      // Escape = clear asset class / cancel
      if (e.key === "Escape") {
        setAssetClass(null);
        return;
      }

      // Ctrl+1-4 = switch panels
      if (e.ctrlKey && e.key >= "1" && e.key <= "4") {
        e.preventDefault();
        setActivePanel(parseInt(e.key) - 1);
        return;
      }
    };

    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [setAssetClass, setActivePanel, toggleKeyboard]);
}
