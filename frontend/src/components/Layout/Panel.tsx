import { type PanelState } from "../../stores/terminal";

// View components
import CompanyOverview from "../Data/CompanyOverview";
import FinancialStatements from "../Data/FinancialStatements";
import AnalystRatings from "../Data/AnalystRatings";
import EarningsEstimates from "../Data/EarningsEstimates";
import RelativeValue from "../Data/RelativeValue";
import SupplyChain from "../Data/SupplyChain";
import CreditRatings from "../Data/CreditRatings";
import WACCCalculator from "../Data/WACCCalculator";
import PriceChart from "../Charts/PriceChart";
import VolSurface from "../Charts/VolSurface";
import HeatMap from "../Charts/HeatMap";
import YieldCurve from "../Charts/YieldCurve";
import PortfolioView from "../Portfolio/PortfolioView";
import RiskMetrics from "../Portfolio/RiskMetrics";
import EquityScreener from "../Screening/EquityScreener";
import Backtester from "../Screening/Backtester";
import GlobalMarket from "../Monitor/GlobalMarket";
import SovereignDebt from "../Monitor/SovereignDebt";
import PredictionMarket from "../Monitor/PredictionMarket";
import Dine from "../Lifestyle/Dine";
import Posh from "../Lifestyle/Posh";
import Help from "../Terminal/Help";

interface PanelProps {
  panel: PanelState;
  isActive: boolean;
}

/** Maps view names from the backend to React components. */
const VIEW_MAP: Record<string, React.FC<{ data: any; ticker?: string | null }>> = {
  CompanyOverview,
  FinancialStatements,
  AnalystRatings,
  EarningsEstimates,
  RelativeValue,
  SupplyChain,
  CreditRatings,
  WACCCalculator,
  PriceChart,
  VolSurface,
  HeatMap,
  YieldCurve,
  PortfolioView,
  RiskMetrics,
  EquityScreener,
  Backtester,
  GlobalMarket,
  SovereignDebt,
  PredictionMarket,
  Dine,
  Posh,
  Help,
};

export default function Panel({ panel, isActive }: PanelProps) {
  const { view, data, command, ticker, loading, error } = panel;

  // Panel header
  const headerLabel = ticker
    ? `${ticker} ${command}`
    : command || "PANEL";

  return (
    <>
      <div className="panel-header">
        <span>{headerLabel}</span>
        <span className={`text-[10px] ${isActive ? "text-bb-green" : "text-bb-muted"}`}>
          {isActive ? "ACTIVE" : `PANEL ${panel.id + 1}`}
        </span>
      </div>
      <div className="panel-body">
        {loading && (
          <div className="flex items-center justify-center h-full text-bb-orange">
            <span className="animate-pulse">Loading...</span>
          </div>
        )}

        {error && (
          <div className="text-bb-red p-4">
            <span className="font-bold">ERROR: </span>{error}
          </div>
        )}

        {!loading && !error && view === "empty" && (
          <div className="flex items-center justify-center h-full text-bb-muted text-sm">
            <div className="text-center">
              <div className="text-bb-orange text-lg mb-2">OPENTERMINAL</div>
              <div>Type a command below and press Enter or click GO</div>
              <div className="mt-1">Example: AAPL DES &lt;GO&gt;</div>
              <div className="mt-1">Type HELP &lt;GO&gt; for all commands</div>
            </div>
          </div>
        )}

        {!loading && !error && view !== "empty" && (
          (() => {
            const ViewComponent = VIEW_MAP[view];
            if (!ViewComponent) {
              return <div className="text-bb-red p-4">Unknown view: {view}</div>;
            }
            return <ViewComponent data={data} ticker={ticker} />;
          })()
        )}
      </div>
    </>
  );
}
