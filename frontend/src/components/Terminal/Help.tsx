interface Props {
  data: any;
  ticker?: string | null;
}

export default function Help({ data }: Props) {
  if (!data) return null;

  if (data.mode === "detail" && data.command) {
    const cmd = data.command;
    return (
      <div className="p-4">
        <div className="text-bb-orange text-lg font-bold mb-2">{cmd.name}</div>
        <div className="text-bb-white mb-4">{cmd.description}</div>
        <div className="text-bb-muted text-sm">
          <span className="text-bb-amber">Usage: </span>
          <span className="text-bb-white font-mono">{cmd.usage}</span>
        </div>
      </div>
    );
  }

  // Overview mode
  const commands = data.commands || {};
  const keyboard = data.keyboard || {};
  const quickStart = data.quick_start || [];

  return (
    <div className="p-4 overflow-auto">
      {/* Quick Start */}
      <div className="mb-6">
        <div className="text-bb-orange font-bold text-sm mb-2">QUICK START</div>
        {quickStart.map((tip: string, i: number) => (
          <div key={i} className="text-bb-white text-xs mb-1 pl-2">
            {tip}
          </div>
        ))}
      </div>

      {/* All Commands */}
      <div className="mb-6">
        <div className="text-bb-orange font-bold text-sm mb-2">COMMANDS</div>
        <table className="bb-table">
          <thead>
            <tr>
              <th>Command</th>
              <th>Name</th>
              <th>Usage</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(commands).map(([key, cmd]: [string, any]) => (
              <tr key={key}>
                <td className="text-bb-amber font-bold">{key}</td>
                <td>{cmd.name}</td>
                <td className="text-bb-muted">{cmd.usage}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Keyboard Reference */}
      {keyboard.yellow_keys && (
        <div>
          <div className="text-bb-orange font-bold text-sm mb-2">KEYBOARD REFERENCE</div>
          <div className="grid grid-cols-3 gap-4">
            <div>
              <div className="text-bb-yellow text-xs font-bold mb-1">YELLOW (Sectors)</div>
              {Object.entries(keyboard.yellow_keys).map(([key, desc]: [string, any]) => (
                <div key={key} className="text-xs mb-1">
                  <span className="text-bb-amber">{key}</span>
                  <span className="text-bb-muted ml-2">{desc}</span>
                </div>
              ))}
            </div>
            <div>
              <div className="text-bb-green text-xs font-bold mb-1">GREEN (Actions)</div>
              {Object.entries(keyboard.green_keys).map(([key, desc]: [string, any]) => (
                <div key={key} className="text-xs mb-1">
                  <span className="text-bb-green">{key}</span>
                  <span className="text-bb-muted ml-2">{desc}</span>
                </div>
              ))}
            </div>
            <div>
              <div className="text-bb-red text-xs font-bold mb-1">RED (Control)</div>
              {Object.entries(keyboard.red_keys).map(([key, desc]: [string, any]) => (
                <div key={key} className="text-xs mb-1">
                  <span className="text-bb-red">{key}</span>
                  <span className="text-bb-muted ml-2">{desc}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
