"use client";

import React from "react";
import dynamic from "next/dynamic";

const Plot = dynamic(() => import("react-plotly.js"), { ssr: false });

export interface HeadingFrequencyItem {
  heading: string;
  count: number;
}

interface HeadingFrequencyChartProps {
  data: HeadingFrequencyItem[];
}

export default function HeadingFrequencyChart({
  data,
}: HeadingFrequencyChartProps) {
  // Sort highest → lowest
  const sorted = [...data].sort((a, b) => b.count - a.count);

  return (
    <div className="data-chart-card">
      <div className="data-chart-header data-chart-header--stack">
        <div>
          <p className="data-chart-eyebrow">Section Headings</p>
          <h3>Most Common Headings Across Contracts</h3>
          <p className="data-chart-subtitle">
            Frequency of unique headings extracted from all uploaded contracts.
          </p>
        </div>
      </div>

      <div className="data-chart-body">
        <Plot
          data={[
            {
              type: "bar",
              orientation: "h",
              x: sorted.map((item) => item.count),
              y: sorted.map((item) => item.heading),
              marker: { color: "#1d4ed8" },
              hovertemplate: "<b>%{y}</b><br>Occurrences: %{x}<extra></extra>",
            },
          ]}
          layout={{
            autosize: true,
            margin: { l: 200, r: 40, t: 20, b: 40 },
            xaxis: {
              title: { text: "Count", font: { size: 12 } },
              tickfont: { size: 11 },
            },
            yaxis: {
              automargin: true,
              tickfont: { size: 11 },
            },
            showlegend: false,
            plot_bgcolor: "rgba(0,0,0,0)",
            paper_bgcolor: "rgba(0,0,0,0)",
          }}
          config={{
            responsive: true,
            displaylogo: false,
            toImageButtonOptions: {
              filename: "heading-frequency-chart",
            },
          }}
          style={{ width: "100%", height: "100%" }}
        />
      </div>
    </div>
  );
}
