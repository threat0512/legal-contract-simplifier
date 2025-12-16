"use client";

import React from "react";
import dynamic from "next/dynamic";

const Plot = dynamic(() => import("react-plotly.js"), { ssr: false });

export interface SentencesPerContractEntry {
  contract_id: string;
  contract_name: string;
  sentence_count: number;
}

interface SentencesPerContractChartProps {
  data: SentencesPerContractEntry[];
}

export default class SentencesPerContractChart extends React.Component<SentencesPerContractChartProps> {
  render() {
    const chartData = [...this.props.data]
      .sort((a, b) => b.sentence_count - a.sentence_count)
      .slice(0, 12);

    return (
      <div className="data-chart-card">
        <div className="data-chart-header">
          <div>
            <p className="data-chart-eyebrow">Sentence Volume</p>
            <h3>Sentences per contract</h3>
            <p className="data-chart-subtitle">
              Showing top {chartData.length} contracts by total sentence count
            </p>
          </div>
        </div>

        <div className="data-chart-body">
          <Plot
            data={[
              {
                type: "bar",
                orientation: "h",
                x: chartData.map((item) => item.sentence_count),
                y: chartData.map((item) => item.contract_name),
                marker: { color: "#2563eb" },
                hovertemplate: "%{y}<br>Sentences: %{x}<extra></extra>",
              },
            ]}
            layout={{
              autosize: true,
              margin: { l: 200, r: 20, t: 20, b: 40 },
              xaxis: {
                title: {
                  text: "Number of Sentences",
                  font: { size: 12, color: "#374151" },
                },
                tickfont: { size: 11, color: "#4b5563" },
                rangemode: "tozero",
              },
              yaxis: {
                automargin: true,
                tickfont: { size: 11, color: "#4b5563" },
              },
              showlegend: false,
              plot_bgcolor: "rgba(0,0,0,0)",
              paper_bgcolor: "rgba(0,0,0,0)",
            }}
            config={{
              responsive: true,
              displaylogo: false,
              toImageButtonOptions: {
                filename: "sentences-per-contract",
              },
            }}
            style={{ width: "100%", height: "100%" }}
          />
        </div>
      </div>
    );
  }
}
