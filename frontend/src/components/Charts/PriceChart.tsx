import { useEffect, useRef } from "react";

interface Props {
  data: any;
  ticker?: string | null;
}

/** GP — Price Chart with technical indicators (Plotly candlestick) */
export default function PriceChart({ data, ticker }: Props) {
  const chartRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!data?.ohlcv || !chartRef.current) return;

    // Dynamic import of Plotly to avoid SSR issues
    import("plotly.js-dist-min").then((Plotly) => {
      const ohlcv = data.ohlcv;
      const dates = ohlcv.map((d: any) => d.date);
      const traces: any[] = [];

      // Candlestick
      traces.push({
        type: "candlestick",
        x: dates,
        open: ohlcv.map((d: any) => d.open),
        high: ohlcv.map((d: any) => d.high),
        low: ohlcv.map((d: any) => d.low),
        close: ohlcv.map((d: any) => d.close),
        increasing: { line: { color: "#00c853" } },
        decreasing: { line: { color: "#ff1744" } },
        name: ticker || "",
      });

      // SMA overlays
      const indicators = data.indicators || {};
      if (indicators.sma50) {
        traces.push({
          type: "scatter",
          mode: "lines",
          x: indicators.sma50.map((d: any) => d.date),
          y: indicators.sma50.map((d: any) => d.sma_50 || d.value),
          line: { color: "#448aff", width: 1 },
          name: "SMA 50",
        });
      }
      if (indicators.sma200) {
        traces.push({
          type: "scatter",
          mode: "lines",
          x: indicators.sma200.map((d: any) => d.date),
          y: indicators.sma200.map((d: any) => d.sma_200 || d.value),
          line: { color: "#ff8c00", width: 1 },
          name: "SMA 200",
        });
      }

      const layout = {
        paper_bgcolor: "#111111",
        plot_bgcolor: "#0a0a0a",
        font: { family: "IBM Plex Mono", size: 10, color: "#e0e0e0" },
        title: { text: `${ticker} Price`, font: { color: "#ff8c00", size: 14 } },
        xaxis: {
          rangeslider: { visible: false },
          gridcolor: "#2a2a2a",
          linecolor: "#2a2a2a",
        },
        yaxis: { gridcolor: "#2a2a2a", linecolor: "#2a2a2a" },
        margin: { t: 40, r: 20, b: 40, l: 60 },
        showlegend: true,
        legend: { x: 0, y: 1, bgcolor: "rgba(0,0,0,0)" },
      };

      Plotly.newPlot(chartRef.current!, traces, layout, {
        responsive: true,
        displayModeBar: true,
        modeBarButtonsToRemove: ["lasso2d", "select2d"],
      });
    }).catch(() => {
      // Plotly not available — show raw data table instead
    });

    return () => {
      if (chartRef.current) {
        import("plotly.js-dist-min").then((Plotly) => {
          Plotly.purge(chartRef.current!);
        }).catch(() => {});
      }
    };
  }, [data, ticker]);

  if (!data?.ohlcv) return <div className="text-bb-muted p-4">No price data.</div>;

  return (
    <div className="h-full w-full">
      <div ref={chartRef} className="h-full w-full" />
    </div>
  );
}
