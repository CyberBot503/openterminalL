import { useTerminalStore } from "../../stores/terminal";
import Panel from "./Panel";

/**
 * Bloomberg-style 4-panel grid layout.
 * Panels can display different views simultaneously.
 * Active panel is highlighted with an orange border.
 */
export default function PanelGrid() {
  const panels = useTerminalStore((s) => s.panels);
  const activePanel = useTerminalStore((s) => s.activePanel);
  const setActivePanel = useTerminalStore((s) => s.setActivePanel);

  return (
    <div className="h-full grid grid-cols-2 grid-rows-2 gap-[2px] p-[2px]">
      {panels.map((panel) => (
        <div
          key={panel.id}
          className={`panel cursor-pointer ${
            panel.id === activePanel
              ? "border-bb-orange"
              : "border-bb-border"
          }`}
          onClick={() => setActivePanel(panel.id)}
        >
          <Panel panel={panel} isActive={panel.id === activePanel} />
        </div>
      ))}
    </div>
  );
}
