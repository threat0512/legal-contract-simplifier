"use client";

import React from "react";
import dynamic from "next/dynamic";

const Plot = dynamic(() => import("react-plotly.js"), { ssr: false });

interface PageLengthEntry {
  page_range: string;
  contract_count: number;
}

interface Props {
  data: PageLengthEntry[];
}

export default function ContractPageLengthChart({ data }: Props) {
  return (
    <div className="data-chart-card data-chart-card--page-length">
      <div className="data-chart-header">
        <div>
          <p className="data-chart-eyebrow">Contract Lengths</p>
          <h3>Distribution of Contract Page Lengths</h3>
          <p className="data-chart-subtitle">Grouped by page ranges</p>
        </div>
      </div>

      <div className="data-chart-body data-chart-body--page-length">
        <Plot
          data={[
            {
              type: "bar",
              x: data.map((b) => b.page_range),
              y: data.map((b) => b.contract_count),
              hovertemplate: "%{x}<br>Contracts: %{y}<extra></extra>",
              marker: { color: "#2563eb" },
            },
          ]}
          layout={{
            autosize: true,
            margin: { l: 60, r: 20, t: 20, b: 50 },
            xaxis: {
              title: { text: "Page Range", font: { size: 12 } },
              tickfont: { size: 11 },
            },
            yaxis: {
              title: { text: "Contracts", font: { size: 12 } },
              tickfont: { size: 11 },
              rangemode: "tozero",
            },
            showlegend: false,
            plot_bgcolor: "rgba(0,0,0,0)",
            paper_bgcolor: "rgba(0,0,0,0)",
          }}
          config={{
            responsive: true,
            displaylogo: false,
            toImageButtonOptions: {
              format: "jpeg",
              filename: "contract-page-length-distribution",
            },
          }}
          style={{ width: "100%", height: "100%" }}
        />
      </div>
    </div>
  );
}
