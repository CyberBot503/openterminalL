import { formatNumber, formatCompact } from "../../utils/formatters";

interface Props {
  data: any;
  ticker?: string | null;
}

/** WACC — Weighted Average Cost of Capital */
export default function WACCCalculator({ data, ticker }: Props) {
  if (!data) return null;

  return (
    <div className="p-4 overflow-auto text-xs">
      <div className="text-bb-orange font-bold text-sm mb-3">
        {data.ticker || ticker} — WACC
      </div>

      {/* Big WACC number */}
      <div className="text-center mb-6">
        <div className="text-5xl font-bold text-bb-amber">{data.wacc}%</div>
        <div className="text-bb-muted text-sm mt-1">Weighted Average Cost of Capital</div>
      </div>

      {/* Component breakdown */}
      <div className="grid grid-cols-2 gap-4 mb-4">
        <div className="bg-bb-bg p-3 rounded">
          <div className="text-bb-blue text-[10px] font-bold uppercase mb-2">Cost of Equity</div>
          <div className="text-2xl font-bold text-bb-white">{data.cost_of_equity}%</div>
          <div className="text-bb-muted text-[10px] mt-1">
            Weight: {data.weight_equity}%
          </div>
          <div className="mt-2 space-y-1">
            <DetailRow label="Risk-Free Rate" value={`${data.risk_free_rate}%`} />
            <DetailRow label="Beta" value={formatNumber(data.beta)} />
            <DetailRow label="Equity Risk Premium" value={`${data.equity_risk_premium}%`} />
          </div>
        </div>

        <div className="bg-bb-bg p-3 rounded">
          <div className="text-bb-cyan text-[10px] font-bold uppercase mb-2">Cost of Debt</div>
          <div className="text-2xl font-bold text-bb-white">{data.cost_of_debt}%</div>
          <div className="text-bb-muted text-[10px] mt-1">
            Weight: {data.weight_debt}%
          </div>
          <div className="mt-2 space-y-1">
            <DetailRow label="Tax Rate" value={`${data.tax_rate}%`} />
            <DetailRow label="Total Debt" value={formatCompact(data.total_debt)} />
            <DetailRow label="After-Tax Cost" value={`${(data.cost_of_debt * (1 - data.tax_rate / 100)).toFixed(2)}%`} />
          </div>
        </div>
      </div>

      {/* Capital structure bar */}
      <div className="mb-2">
        <div className="text-bb-amber text-[10px] font-bold uppercase mb-1">Capital Structure</div>
        <div className="h-6 bg-bb-bg rounded overflow-hidden flex">
          <div
            className="bg-bb-blue h-full flex items-center justify-center text-[10px] font-bold"
            style={{ width: `${data.weight_equity}%` }}
          >
            Equity {data.weight_equity}%
          </div>
          <div
            className="bg-bb-cyan h-full flex items-center justify-center text-[10px] font-bold text-black"
            style={{ width: `${data.weight_debt}%` }}
          >
            Debt {data.weight_debt}%
          </div>
        </div>
      </div>
    </div>
  );
}

function DetailRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between text-[10px]">
      <span className="text-bb-muted">{label}</span>
      <span className="text-bb-white">{value}</span>
    </div>
  );
}
