import { getCommandSuggestions } from "../../utils/commandParser";

interface Props {
  input: string;
  onSelect: (command: string) => void;
  onClose: () => void;
}

const COMMAND_DESCRIPTIONS: Record<string, string> = {
  DES: "Company Description",
  FA: "Financial Analysis",
  RV: "Relative Valuation",
  EE: "Earnings Estimates",
  ANR: "Analyst Recommendations",
  GP: "Price Chart",
  OVDV: "Volatility Surface",
  IMAP: "Intraday Market Map",
  PORT: "Portfolio & Risk",
  EQS: "Equity Screener",
  BTST: "Backtesting",
  WACC: "Cost of Capital",
  SPLC: "Supply Chain",
  CRPR: "Credit Ratings",
  GMM: "Global Market Monitor",
  SOVM: "Sovereign Debt",
  WSL: "Prediction Markets",
  DINE: "Restaurant Reviews",
  POSH: "Classifieds",
  HELP: "Help & Documentation",
};

export default function AutoComplete({ input, onSelect, onClose }: Props) {
  // Get the last token for matching
  const tokens = input.trim().split(/\s+/);
  const lastToken = tokens[tokens.length - 1] || "";
  const suggestions = getCommandSuggestions(lastToken);

  if (suggestions.length === 0) return null;

  return (
    <div className="absolute bottom-full left-0 right-0 bg-bb-panel border border-bb-border shadow-xl max-h-64 overflow-y-auto">
      {suggestions.map((cmd) => (
        <button
          key={cmd}
          onClick={() => onSelect(cmd)}
          className="w-full text-left px-4 py-2 hover:bg-bb-border/50 flex items-center gap-4 transition"
        >
          <span className="text-bb-orange font-bold text-sm w-12">{cmd}</span>
          <span className="text-bb-muted text-xs">
            {COMMAND_DESCRIPTIONS[cmd] || ""}
          </span>
        </button>
      ))}
    </div>
  );
}
