/**
 * Parse Bloomberg-style command input.
 *
 * Examples:
 *   "AAPL DES <GO>"    -> { ticker: "AAPL", command: "DES" }
 *   "AAPL US EQUITY GP" -> { ticker: "AAPL", command: "GP" }
 *   "GMM"               -> { ticker: null, command: "GMM" }
 *   "EQS PE < 15"       -> { ticker: null, command: "EQS", args: "PE < 15" }
 */

const KNOWN_COMMANDS = new Set([
  "DES", "FA", "RV", "EE", "ANR", "GP", "OVDV", "IMAP",
  "PORT", "EQS", "BTST", "WACC", "SPLC", "CRPR",
  "GMM", "SOVM", "WSL", "DINE", "POSH", "HELP",
]);

const ASSET_CLASSES = new Set([
  "EQUITY", "GOVT", "CORP", "CMDTY", "INDEX",
  "CURNCY", "MTGE", "MUNI", "PFD", "M-MKT",
]);

export interface ParsedInput {
  raw: string;
  ticker: string | null;
  command: string;
  assetClass: string | null;
  args: string;
}

export function parseInput(raw: string): ParsedInput {
  // Strip <GO> and normalize
  const cleaned = raw.replace(/<\s*GO\s*>/gi, "").trim().toUpperCase();
  const tokens = cleaned.split(/\s+/);

  let ticker: string | null = null;
  let command = "";
  let assetClass: string | null = null;
  const argTokens: string[] = [];
  let commandFound = false;

  for (const tok of tokens) {
    if (!commandFound && KNOWN_COMMANDS.has(tok)) {
      command = tok;
      commandFound = true;
    } else if (commandFound) {
      argTokens.push(tok);
    } else if (ASSET_CLASSES.has(tok)) {
      assetClass = tok;
    } else if (tok === "US" || tok === "GB" || tok === "JP") {
      // Country codes — skip
    } else if (!ticker) {
      ticker = tok;
    }
  }

  // If no command found but we have a ticker, default to DES
  if (!command && ticker) {
    command = "DES";
  }

  return {
    raw,
    ticker,
    command,
    assetClass,
    args: argTokens.join(" "),
  };
}

export function getCommandSuggestions(partial: string): string[] {
  const upper = partial.toUpperCase().trim();
  if (!upper) return [];

  return Array.from(KNOWN_COMMANDS)
    .filter((cmd) => cmd.startsWith(upper))
    .sort();
}
