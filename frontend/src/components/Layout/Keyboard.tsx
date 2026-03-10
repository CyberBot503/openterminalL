import { useTerminalStore } from "../../stores/terminal";
import { useCommand } from "../../hooks/useCommand";

/**
 * Virtual Bloomberg keyboard overlay.
 * Color-coded keys: Yellow (asset class), Green (action), Red (control).
 */
export default function Keyboard() {
  const setAssetClass = useTerminalStore((s) => s.setAssetClass);
  const toggleKeyboard = useTerminalStore((s) => s.toggleKeyboard);
  const { execute } = useCommand();

  const yellowKeys = [
    { label: "GOVT", key: "GOVT" },
    { label: "CORP", key: "CORP" },
    { label: "EQUITY", key: "EQUITY" },
    { label: "CMDTY", key: "CMDTY" },
    { label: "INDEX", key: "INDEX" },
    { label: "CURNCY", key: "CURNCY" },
    { label: "MTGE", key: "MTGE" },
    { label: "MUNI", key: "MUNI" },
    { label: "PFD", key: "PFD" },
    { label: "M-MKT", key: "M-MKT" },
  ];

  const greenKeys = [
    { label: "GO", action: () => {} },
    { label: "MENU", action: () => execute("HELP") },
    { label: "HELP", action: () => execute("HELP") },
    { label: "PAGE FWD", action: () => {} },
    { label: "PAGE BKWD", action: () => {} },
  ];

  const redKeys = [
    { label: "CANCEL", action: () => setAssetClass(null) },
    { label: "CONN/DEFAULT", action: () => {} },
  ];

  return (
    <div className="fixed inset-0 bg-black/80 z-50 flex items-end justify-center p-4">
      <div className="bg-bb-panel border border-bb-border rounded-lg p-6 max-w-4xl w-full">
        {/* Close button */}
        <div className="flex justify-between items-center mb-4">
          <span className="text-bb-orange font-bold text-sm">BLOOMBERG KEYBOARD</span>
          <button
            onClick={toggleKeyboard}
            className="text-bb-muted hover:text-bb-white text-lg"
          >
            ESC
          </button>
        </div>

        {/* Yellow Keys — Asset Classes */}
        <div className="mb-4">
          <div className="text-[10px] text-bb-muted mb-2 uppercase tracking-wider">
            Sector Keys (Yellow)
          </div>
          <div className="flex flex-wrap gap-2">
            {yellowKeys.map((k) => (
              <button
                key={k.key}
                onClick={() => {
                  setAssetClass(k.key);
                  toggleKeyboard();
                }}
                className="key-yellow px-4 py-2 hover:brightness-110 transition cursor-pointer"
              >
                {k.label}
              </button>
            ))}
          </div>
        </div>

        {/* Green Keys — Actions */}
        <div className="mb-4">
          <div className="text-[10px] text-bb-muted mb-2 uppercase tracking-wider">
            Action Keys (Green)
          </div>
          <div className="flex flex-wrap gap-2">
            {greenKeys.map((k) => (
              <button
                key={k.label}
                onClick={() => {
                  k.action();
                  toggleKeyboard();
                }}
                className="key-green px-4 py-2 hover:brightness-110 transition cursor-pointer"
              >
                {k.label}
              </button>
            ))}
          </div>
        </div>

        {/* Red Keys — Control */}
        <div>
          <div className="text-[10px] text-bb-muted mb-2 uppercase tracking-wider">
            Control Keys (Red)
          </div>
          <div className="flex flex-wrap gap-2">
            {redKeys.map((k) => (
              <button
                key={k.label}
                onClick={() => {
                  k.action();
                  toggleKeyboard();
                }}
                className="key-red px-4 py-2 hover:brightness-110 transition cursor-pointer"
              >
                {k.label}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-4 text-[10px] text-bb-muted">
          Keyboard shortcuts: F5-F10 = Yellow keys | F1 = Toggle keyboard | Ctrl+1-4 = Switch panels | Esc = Cancel
        </div>
      </div>
    </div>
  );
}
