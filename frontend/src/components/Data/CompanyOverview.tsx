import { formatCurrency, formatCompact, formatPercent } from "../../utils/formatters";

interface Props {
  data: any;
  ticker?: string | null;
}

/** DES — Company Description / Overview */
export default function CompanyOverview({ data, ticker }: Props) {
  if (!data) return null;

  const p = data.profile || {};
  const m = data.metrics || {};

  return (
    <div className="p-4 overflow-auto text-xs">
      {/* Header */}
      <div className="mb-4">
        <div className="text-bb-orange text-lg font-bold">{p.name || ticker}</div>
        <div className="text-bb-muted">
          {p.exchange} | {p.sector} | {p.industry}
        </div>
        {p.website && (
          <div className="text-bb-blue text-[11px]">{p.website}</div>
        )}
      </div>

      {/* Key metrics grid */}
      <div className="grid grid-cols-4 gap-3 mb-4">
        <MetricBox label="Price" value={formatCurrency(p.price || m.price)} />
        <MetricBox label="Market Cap" value={formatCompact(p.market_cap || m.market_cap)} />
        <MetricBox label="P/E Ratio" value={m.pe_ratio?.toFixed(2) || "—"} />
        <MetricBox label="EPS" value={formatCurrency(m.eps)} />
        <MetricBox label="Beta" value={m.beta?.toFixed(2) || "—"} />
        <MetricBox label="52W High" value={formatCurrency(p.year_high || m.year_high)} />
        <MetricBox label="52W Low" value={formatCurrency(p.year_low || m.year_low)} />
        <MetricBox label="Div Yield" value={formatPercent(m.dividend_yield)} />
        <MetricBox label="Revenue" value={formatCompact(m.revenue)} />
        <MetricBox label="Net Income" value={formatCompact(m.net_income)} />
        <MetricBox label="ROE" value={formatPercent(m.return_on_equity)} />
        <MetricBox label="Debt/Equity" value={m.debt_to_equity?.toFixed(2) || "—"} />
      </div>

      {/* Description */}
      {p.description && (
        <div className="mb-4">
          <div className="text-bb-orange text-[10px] font-bold mb-1 uppercase">Description</div>
          <div className="text-bb-white/80 leading-relaxed text-[11px]">
            {p.description}
          </div>
        </div>
      )}

      {/* Company details */}
      <div className="grid grid-cols-2 gap-x-6 gap-y-1 text-[11px]">
        <DetailRow label="CEO" value={p.ceo} />
        <DetailRow label="Employees" value={p.full_time_employees?.toLocaleString()} />
        <DetailRow label="HQ" value={`${p.city || ""}, ${p.state || ""} ${p.country || ""}`} />
        <DetailRow label="IPO Date" value={p.ipo_date} />
        <DetailRow label="CIK" value={p.cik} />
        <DetailRow label="ISIN" value={p.isin} />
      </div>
    </div>
  );
}

function MetricBox({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-bb-bg p-2 rounded">
      <div className="text-bb-muted text-[9px] uppercase">{label}</div>
      <div className="text-bb-white font-semibold text-sm">{value}</div>
    </div>
  );
}

function DetailRow({ label, value }: { label: string; value?: string }) {
  return (
    <div className="flex justify-between border-b border-bb-border/30 py-1">
      <span className="text-bb-muted">{label}</span>
      <span className="text-bb-white">{value || "—"}</span>
    </div>
  );
}
