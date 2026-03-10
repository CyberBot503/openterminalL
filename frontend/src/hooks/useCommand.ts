import { useCallback } from "react";
import { useTerminalStore } from "../stores/terminal";

/**
 * Hook for executing Bloomberg-style commands.
 * Wraps the terminal store's executeCommand with convenience helpers.
 */
export function useCommand() {
  const executeCommand = useTerminalStore((s) => s.executeCommand);
  const assetClass = useTerminalStore((s) => s.assetClass);

  const execute = useCallback(
    async (input: string) => {
      // If an asset class context is set, prepend it
      let fullInput = input.trim();
      if (assetClass && !input.toUpperCase().includes(assetClass)) {
        // Insert asset class before the command
        const parts = fullInput.split(/\s+/);
        if (parts.length >= 2) {
          // e.g., "AAPL DES" -> "AAPL EQUITY DES"
          fullInput = `${parts[0]} ${assetClass} ${parts.slice(1).join(" ")}`;
        }
      }
      await executeCommand(fullInput);
    },
    [executeCommand, assetClass]
  );

  return { execute };
}
