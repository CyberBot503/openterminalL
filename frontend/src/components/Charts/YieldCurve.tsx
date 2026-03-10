import { useEffect, useRef } from "react";

interface Props {
  data: any;
  ticker?: string | null;
}

/** Yield Curve visualization (used by SOVM) */
export default function YieldCurve({ data }: Props) {
  const chartRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!data?.yield_curve || !chartRef.current) return;

    import("plotly.js-dist-min").then((Plotly) => {
      const yc = data.yield_curve;
      const maturities = Object.keys(yc);
      const yields = Object.values(yc).map((v: any) => v ?? 0);

      const trace = {
        type: "scatter",
        mode: "lines+markers",
        x: maturities,
        y: yields,
        line: { color: "#ff8c00", width: 2 },
        marker: { size: 8, color: "#ffb347" },
        name: "US Treasury",
      };

      const layout = {
        paper_bgcolor: "#111111",
        plot_bgcolor: "#0a0a0a",
        font: { family: "IBM Plex Mono", size: 10, color: "#e0e0e0" },
        title: { text: "US Treasury Yield Curve", font: { color: "#ff8c00", size: 14 } },
        xaxis: { title: "Maturity", gridcolor: "#2a2a2a" },
        yaxis: { title: "Yield %", gridcolor: "#2a2a2a" },
        margin: { t: 40, r: 20, b: 60, l: 60 },
      };

      Plotly.newPlot(chartRef.current!, [trace], layout, { responsive: true });
    }).catch(() => {});

    return () => {
      if (chartRef.current) {
        import("plotly.js-dist-min").then((Plotly) => {
          Plotly.purge(chartRef.current!);
        }).catch(() => {});
      }
    };
  }, [data]);

  if (!data?.yield_curve) return <div className="text-bb-muted p-4">No yield data.</div>;

  return <div ref={chartRef} className="h-full w-full" />;
}
