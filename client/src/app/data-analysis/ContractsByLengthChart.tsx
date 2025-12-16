"use client";

import React from "react";
import dynamic from "next/dynamic";

const Plot = dynamic(() => import("react-plotly.js"), {
  ssr: false,
});

export interface ContractPoint {
  contract_id: string;
  contract_name: string;
  sentence_count: number;
  avg_sentence_length: number;
}

interface ContractsByLengthChartProps {
  contracts: ContractPoint[];
}

export default class ContractsByLengthChart extends React.Component<ContractsByLengthChartProps> {
  render() {
    const chartData = this.props.contracts.map((contract) => ({
      name: contract.contract_name,
      avgLength: contract.avg_sentence_length,
      sentenceCount: contract.sentence_count,
    }));

    return (
      <div className="data-chart-card">
        <div className="data-chart-header">
          <div>
            <p className="data-chart-eyebrow">Contract Complexity</p>
            <h3>Sentence Count vs. Average Word Count</h3>
            <p className="data-chart-subtitle">
              Each point represents one contract.
            </p>
          </div>
        </div>
        <div className="data-chart-body">
          <Plot
            data={[
              {
                type: "scatter",
                mode: "markers",
                x: chartData.map((d) => d.avgLength),
                y: chartData.map((d) => d.sentenceCount),
                text: chartData.map((d) => d.name),
                marker: { color: "#2563eb", size: 10 },
                hovertemplate:
                  "%{text}<br>Avg words: %{x}<br>Sentence count: %{y}<extra></extra>",
              },
            ]}
            layout={{
              autosize: true,
              margin: { l: 80, r: 20, t: 20, b: 50 },
              xaxis: {
                title: {
                  text: "Number of Words",
                  font: { size: 12, color: "#374151" },
                },
                rangemode: "tozero",
                tickfont: { size: 11, color: "#4b5563" },
              },
              yaxis: {
                title: {
                  text: "Number of Sentences",
                  font: { size: 12, color: "#374151" },
                },
                rangemode: "tozero",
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
                filename: "contracts-sentence-complexity",
              },
            }}
            style={{ width: "100%", height: "100%" }}
          />
        </div>
      </div>
    );
  }
}
