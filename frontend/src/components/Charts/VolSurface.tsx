import { useEffect, useRef } from "react";

interface Props {
  data: any;
  ticker?: string | null;
}

/** OVDV — 3D Implied Volatility Surface */
export default function VolSurface({ data, ticker }: Props) {
  const chartRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!data?.surface || data.surface.length === 0 || !chartRef.current) return;

    import("plotly.js-dist-min").then((Plotly) => {
      const surface = data.surface;

      // Group by expiration and strike to build surface mesh
      const expirations = [...new Set(surface.map((s: any) => s.expiration))].sort();
      const strikes = [...new Set(surface.map((s: any) => s.strike))].sort((a: any, b: any) => a - b);

      // Build Z matrix (IV values)
      const z: number[][] = [];
      for (const exp of expirations) {
        const row: number[] = [];
        for (const strike of strikes) {
          const point = surface.find((s: any) => s.expiration === exp && s.strike === strike);
          row.push(point ? point.implied_volatility * 100 : 0);
        }
        z.push(row);
      }

      const trace = {
        type: "surface",
        x: strikes,
        y: expirations.map((_: any, i: number) => i),
        z: z,
        colorscale: [
          [0, "#0a0a0a"],
          [0.25, "#448aff"],
          [0.5, "#00c853"],
          [0.75, "#ff8c00"],
          [1, "#ff1744"],
        ],
        colorbar: {
          title: "IV %",
          titlefont: { color: "#e0e0e0" },
          tickfont: { color: "#e0e0e0" },
        },
      };

      const layout = {
        paper_bgcolor: "#111111",
        font: { family: "IBM Plex Mono", size: 10, color: "#e0e0e0" },
        title: { text: `${ticker} Volatility Surface`, font: { color: "#ff8c00", size: 14 } },
        scene: {
          xaxis: { title: "Strike", gridcolor: "#2a2a2a", color: "#e0e0e0" },
          yaxis: { title: "Expiration", gridcolor: "#2a2a2a", color: "#e0e0e0" },
          zaxis: { title: "IV %", gridcolor: "#2a2a2a", color: "#e0e0e0" },
          bgcolor: "#0a0a0a",
        },
        margin: { t: 40, r: 0, b: 0, l: 0 },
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
  }, [data, ticker]);

  if (!data?.surface || data.surface.length === 0) {
    return <div className="text-bb-muted p-4">No options data available for volatility surface.</div>;
  }

  return (
    <div className="h-full w-full">
      <div ref={chartRef} className="h-full w-full" />
    </div>
  );
}
