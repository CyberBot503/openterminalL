import { useEffect } from "react";
import TopBar from "./components/Layout/TopBar";
import PanelGrid from "./components/Layout/PanelGrid";
import CommandLine from "./components/Terminal/CommandLine";
import Keyboard from "./components/Layout/Keyboard";
import { useTerminalStore } from "./stores/terminal";
import { useMarketStore } from "./stores/market";

export default function App() {
  const showKeyboard = useTerminalStore((s) => s.showKeyboard);
  const connectWs = useMarketStore((s) => s.connect);

  useEffect(() => {
    connectWs();
  }, [connectWs]);

  return (
    <div className="h-screen flex flex-col bg-bb-bg">
      {/* Top ticker bar */}
      <TopBar />

      {/* Main 4-panel workspace */}
      <div className="flex-1 overflow-hidden">
        <PanelGrid />
      </div>

      {/* Command input bar */}
      <CommandLine />

      {/* Virtual keyboard overlay */}
      {showKeyboard && <Keyboard />}
    </div>
  );
}
