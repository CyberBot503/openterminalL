interface Props {
  data: any;
  ticker?: string | null;
}

/** Standalone risk metrics panel (can be split from PORT) */
export default function RiskMetrics({ data }: Props) {
  if (!data) return null;
  // Reuses PortfolioView — this is a placeholder for detailed risk drilldown
  return (
    <div className="p-4 text-xs text-bb-muted">
      Risk metrics detail view. Use PORT &lt;GO&gt; for full portfolio analysis.
    </div>
  );
}
