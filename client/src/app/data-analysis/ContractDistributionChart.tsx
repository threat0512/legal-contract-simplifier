"use client";

import React from "react";
import dynamic from "next/dynamic";

const Plot = dynamic(() => import("react-plotly.js"), {
  ssr: false,
});

interface SentenceLengthPoint {
  length: number;
  count: number;
}

interface ContractDistributionChartProps {
  contracts: Array<{
    contract_id: string;
    contract_name: string;
    sentence_count: number;
    avg_sentence_length: number;
    median_sentence_length: number;
    sentence_length_distribution: SentenceLengthPoint[];
  }>;
}

interface ContractDistributionChartState {
  selectedId: string | null;
}

export default class ContractDistributionChart extends React.Component<
  ContractDistributionChartProps,
  ContractDistributionChartState
> {
  constructor(props: ContractDistributionChartProps) {
    super(props);
    this.state = {
      selectedId:
        props.contracts.length > 0 ? props.contracts[0].contract_id : null,
    };
  }

  handleSelectChange = (event: React.ChangeEvent<HTMLSelectElement>) => {
    this.setState({ selectedId: event.target.value });
  };

  private getSelectedContract() {
    return this.props.contracts.find(
      (contract) => contract.contract_id === this.state.selectedId,
    );
  }

  private buildChartData() {
    const selectedContract = this.getSelectedContract();
    if (!selectedContract) return [];
    return [...selectedContract.sentence_length_distribution]
      .sort((a, b) => a.length - b.length)
      .map((point) => ({
        length: point.length,
        count: point.count,
      }));
  }

  render() {
    const selectedContract = this.getSelectedContract();
    const chartData = this.buildChartData();

    return (
      <div className="data-chart-card">
        <div className="data-chart-header data-chart-header--stack">
          <div>
            <p className="data-chart-eyebrow">Per Contract View</p>
            <h3>Sentence Length vs Count</h3>
            <p className="data-chart-subtitle">
              Visualise how sentence lengths are distributed for a single
              contract.
            </p>
          </div>
          <div className="data-chart-controls">
            <label className="data-chart-label" htmlFor="contract-selector">
              Contract
            </label>
            <select
              id="contract-selector"
              className="data-chart-select"
              value={this.state.selectedId ?? ""}
              onChange={this.handleSelectChange}
            >
              {this.props.contracts.map((contract) => (
                <option key={contract.contract_id} value={contract.contract_id}>
                  {contract.contract_name}
                </option>
              ))}
            </select>
          </div>
        </div>

        {selectedContract && (
          <div className="sentence-stats">
            <div className="sentence-stat">
              <span className="label">Sentences</span>
              <span className="value">{selectedContract.sentence_count}</span>
            </div>
            <div className="sentence-stat">
              <span className="label">Avg length</span>
              <span className="value">
                {selectedContract.avg_sentence_length} words
              </span>
            </div>
            <div className="sentence-stat">
              <span className="label">Median length</span>
              <span className="value">
                {selectedContract.median_sentence_length} words
              </span>
            </div>
          </div>
        )}

        <div className="data-chart-body">
          <Plot
            data={[
              {
                type: "bar",
                x: chartData.map((point) => point.length),
                y: chartData.map((point) => point.count),
                marker: { color: "#2563eb" },
                hovertemplate:
                  "Length: %{x} words<br>Count: %{y}<extra></extra>",
              },
            ]}
            layout={{
              autosize: true,
              margin: { l: 80, r: 20, t: 20, b: 60 },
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
                filename: "sentence-length-distribution",
              },
            }}
            style={{ width: "100%", height: "100%" }}
          />
        </div>
      </div>
    );
  }
}
