import { useState, useRef, useEffect } from "react";
import { useTerminalStore } from "../../stores/terminal";
import { useKeyboard } from "../../hooks/useKeyboard";
import AutoComplete from "./AutoComplete";

/**
 * Bloomberg-style command input bar at the bottom of the screen.
 * Type a command and press Enter (= <GO>) to execute.
 */
export default function CommandLine() {
  const [input, setInput] = useState("");
  const [showSuggestions, setShowSuggestions] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const executeCommand = useTerminalStore((s) => s.executeCommand);
  const navigateHistory = useTerminalStore((s) => s.navigateHistory);
  const activePanel = useTerminalStore((s) => s.activePanel);
  const assetClass = useTerminalStore((s) => s.assetClass);
  const toggleKeyboard = useTerminalStore((s) => s.toggleKeyboard);

  // Register keyboard shortcuts
  useKeyboard();

  // Focus input on panel switch
  useEffect(() => {
    inputRef.current?.focus();
  }, [activePanel]);

  const handleSubmit = () => {
    const trimmed = input.trim();
    if (!trimmed) return;
    executeCommand(trimmed);
    setInput("");
    setShowSuggestions(false);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter") {
      e.preventDefault();
      handleSubmit();
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      const prev = navigateHistory("up");
      setInput(prev);
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      const next = navigateHistory("down");
      setInput(next);
    } else if (e.key === "Tab") {
      e.preventDefault();
      setShowSuggestions(!showSuggestions);
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setInput(e.target.value);
    setShowSuggestions(e.target.value.length > 0);
  };

  const handleSuggestionSelect = (cmd: string) => {
    // Replace the last token with the selected command
    const parts = input.trim().split(/\s+/);
    if (parts.length > 1) {
      parts[parts.length - 1] = cmd;
      setInput(parts.join(" ") + " ");
    } else {
      setInput(cmd + " ");
    }
    setShowSuggestions(false);
    inputRef.current?.focus();
  };

  return (
    <div className="relative shrink-0">
      {/* Autocomplete dropdown */}
      {showSuggestions && (
        <AutoComplete
          input={input}
          onSelect={handleSuggestionSelect}
          onClose={() => setShowSuggestions(false)}
        />
      )}

      {/* Command bar */}
      <div className="h-10 bg-bb-bg border-t border-bb-border flex items-center px-3 gap-3">
        {/* Panel indicator */}
        <span className="text-bb-green text-xs font-bold">
          {activePanel + 1}
        </span>

        {/* Asset class context */}
        {assetClass && (
          <span className="key-yellow text-[10px]">{assetClass}</span>
        )}

        {/* Input */}
        <input
          ref={inputRef}
          type="text"
          value={input}
          onChange={handleChange}
          onKeyDown={handleKeyDown}
          placeholder="Enter command... (e.g. AAPL DES)"
          className="command-input flex-1"
          autoFocus
          spellCheck={false}
          autoComplete="off"
        />

        {/* GO button */}
        <button
          onClick={handleSubmit}
          className="key-green px-4 py-1 hover:brightness-110 transition cursor-pointer"
        >
          GO
        </button>

        {/* Keyboard toggle */}
        <button
          onClick={toggleKeyboard}
          className="text-bb-muted hover:text-bb-orange text-xs transition"
          title="Toggle keyboard (F1)"
        >
          KB
        </button>
      </div>
    </div>
  );
}
