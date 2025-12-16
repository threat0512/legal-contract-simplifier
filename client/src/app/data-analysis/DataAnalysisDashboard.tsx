"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import ContractsByLengthChart from "./ContractsByLengthChart";
import SentencesPerContractChart, {
  SentencesPerContractEntry,
} from "./SentencesPerContractChart";
import ContractDistributionChart from "./ContractDistributionChart";
import ContractPageLengthChart from "./ContractPageLength";
import "./data-analysis.css";
import HeadingFrequency, { HeadingFrequencyItem } from "./HeadingFrequency";

interface SentenceLengthPoint {
  length: number;
  count: number;
}

interface ContractSentenceStats {
  contract_id: string;
  contract_name: string;
  sentence_count: number;
  avg_sentence_length: number;
  median_sentence_length: number;
  min_sentence_length: number;
  max_sentence_length: number;
  sentence_length_distribution: SentenceLengthPoint[];
}

interface PageLengthEntry {
  page_range: string;
  contract_count: number;
}

interface SkippedContract {
  contract_id: string;
  contract_name: string;
  reason: string;
}

interface SentenceLengthResponse {
  total_contracts: number;
  processed_contracts: number;
  total_sentences: number;
  average_sentence_length: number;
  median_sentence_length: number;
  contracts: ContractSentenceStats[];
  sentences_per_contract: SentencesPerContractEntry[];
  skipped_contracts: SkippedContract[];
  generated_at: string;
  message?: string;
}

export default function DataAnalysisDashboard() {
  const [data, setData] = useState<SentenceLengthResponse | null>(null);
  const [pageLengths, setPageLengths] = useState<PageLengthEntry[]>([]);
  const [headingFrequencies, setHeadingFrequencies] = useState<
    HeadingFrequencyItem[]
  >([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Add these for loading progress
  const [loadingStage, setLoadingStage] = useState("");
  const [progressPercentage, setProgressPercentage] = useState(0);

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError(null);
    setProgressPercentage(0);

    try {
      const BASE_URL =
        process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ||
        "http://localhost:5001";

      setLoadingStage("Initializing analysis...");
      setProgressPercentage(5);
      await new Promise((resolve) => setTimeout(resolve, 300));

      setLoadingStage("Fetching sentence analytics...");
      setProgressPercentage(20);

      const res = await fetch(`${BASE_URL}/api/data-analysis/sentence-lengths`);
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(
          errData.message || errData.error || "Failed to load analytics",
        );
      }

      setLoadingStage("Processing contract data...");
      setProgressPercentage(40);

      const payload: SentenceLengthResponse = await res.json();
      setData(payload);

      /* ---------------- Page Lengths ---------------- */
      setLoadingStage("Loading page length distribution...");
      setProgressPercentage(60);

      const pageLengthRes = await fetch(
        `${BASE_URL}/api/data-analysis/page-lengths`,
      );
      const rawPage = await pageLengthRes.text();
      let pageLengthData: any = null;

      try {
        pageLengthData = JSON.parse(rawPage);
      } catch {
        console.error("Invalid JSON from /page-lengths:", rawPage);
      }

      if (pageLengthData?.histogram) {
        setPageLengths(pageLengthData.histogram);
      } else {
        console.warn("Unexpected /page-lengths response:", pageLengthData);
      }

      /* ---------------- Heading Frequencies ---------------- */
      setLoadingStage("Analyzing heading frequencies...");
      setProgressPercentage(80);

      const headingRes = await fetch(
        `${BASE_URL}/api/data-analysis/heading-frequencies`,
      );
      const rawHeading = await headingRes.text();
      let headingData: any = null;

      try {
        headingData = JSON.parse(rawHeading);
      } catch {
        console.error("Invalid JSON from /heading-frequencies:", rawHeading);
      }

      if (headingData?.heading_frequencies) {
        setHeadingFrequencies(headingData.heading_frequencies);
      } else {
        console.warn("Unexpected /heading-frequencies response:", headingData);
      }

      setProgressPercentage(100);
      setLoadingStage("Complete!");
      await new Promise((resolve) => setTimeout(resolve, 500));
    } catch (err) {
      const msg =
        err instanceof Error ? err.message : "Unable to load analytics";
      setError(msg);
    } finally {
      setLoading(false);
      setLoadingStage("");
      setProgressPercentage(0);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const skippedMessage = useMemo(() => {
    if (!data || data.skipped_contracts.length === 0) return null;
    const first = data.skipped_contracts[0];
    const extra = data.skipped_contracts.length - 1;
    return extra > 0
      ? `${first.contract_name} and ${extra} more could not be analysed (${first.reason}).`
      : `${first.contract_name} could not be analysed (${first.reason}).`;
  }, [data]);

  const pdfContracts = useMemo(() => {
    if (!data) return [];
    return data.contracts.filter((c) =>
      c.contract_name.toLowerCase().endsWith(".pdf"),
    );
  }, [data]);

  return (
    <>
      {/* Loading Progress Overlay */}
      {loading && (
        <div className="loading-overlay">
          <div className="loading-modal">
            <div className="loading-content">
              <div className="loading-spinner">
                <svg className="spinner-ring" viewBox="0 0 50 50">
                  <circle
                    className="spinner-path"
                    cx="25"
                    cy="25"
                    r="20"
                    fill="none"
                    strokeWidth="4"
                  />
                </svg>
              </div>

              <div className="loading-title">Analyzing Data</div>
              <div className="loading-stage">{loadingStage}</div>

              <div className="progress-bar-container">
                <div
                  className="progress-bar-fill"
                  style={{ width: `${progressPercentage}%` }}
                />
              </div>
              <div className="progress-percentage">{progressPercentage}%</div>

              <p className="loading-message">
                Processing contract analytics and generating visualizations...
              </p>
            </div>
          </div>
        </div>
      )}

      <div className="data-analysis-page data-analysis-animate">
        <div className="data-analysis-header">
          <div>
            <h2 className="hero-title">Data Analysis Dashboard</h2>
            <p className="hero-description">
              Explore key analytics of your uploaded files with downloadable
              charts for further analysis.
            </p>
          </div>
          <div className="data-analysis-header-actions"></div>
          <button
            className="data-analysis-refresh"
            onClick={fetchData}
            disabled={loading}
          >
            {loading ? (
              <>
                <svg
                  className="button-spinner"
                  viewBox="0 0 24 24"
                  width="16"
                  height="16"
                  style={{ marginRight: "0.5rem" }}
                >
                  <circle
                    cx="12"
                    cy="12"
                    r="10"
                    stroke="currentColor"
                    strokeWidth="3"
                    fill="none"
                    opacity="0.25"
                  />
                  <path
                    d="M22 12a10 10 0 0 0-10-10"
                    stroke="currentColor"
                    strokeWidth="3"
                    fill="none"
                    strokeLinecap="round"
                  />
                </svg>
                Refreshing…
              </>
            ) : (
              "Refresh data"
            )}
          </button>
        </div>

        {error && (
          <div className="data-analysis-alert data-analysis-alert--error">
            {error}
          </div>
        )}

        {!loading && data && (
          <>
            {data.message && (
              <div className="data-analysis-alert">{data.message}</div>
            )}

            <div className="data-analysis-metrics">
              <div className="data-analysis-metric-card">
                <p className="data-analysis-metric-label">Contracts analysed</p>
                <p className="data-analysis-metric-value">
                  {data.processed_contracts}
                </p>
                <p className="data-analysis-metric-subtext">
                  of {data.total_contracts} uploads ({data.total_sentences}{" "}
                  sentences)
                </p>
              </div>

              <div className="data-analysis-metric-card">
                <p className="data-analysis-metric-label">
                  Average words per sentence
                </p>
                <p className="data-analysis-metric-value data-analysis-metric-value--accent">
                  {data.average_sentence_length}
                </p>
                <p className="data-analysis-metric-subtext">
                  Median: {data.median_sentence_length}
                </p>
              </div>

              <div className="data-analysis-metric-card">
                <p className="data-analysis-metric-label">Last updated</p>
                <p className="data-analysis-metric-value">
                  {new Date(data.generated_at).toLocaleString(undefined, {
                    dateStyle: "medium",
                    timeStyle: "short",
                  })}
                </p>
              </div>
            </div>

            <div className="data-analysis-chart-grid">
              <ContractsByLengthChart contracts={data.contracts} />

              {pageLengths.length > 0 && (
                <ContractPageLengthChart data={pageLengths} />
              )}
            </div>

            <SentencesPerContractChart data={data.sentences_per_contract} />
            {headingFrequencies.length > 0 && (
              <HeadingFrequency data={headingFrequencies} />
            )}
            <ContractDistributionChart contracts={data.contracts} />

            <div className="data-analysis-table-card">
              <div className="data-analysis-table-header">
                <div className="table-header-left">
                  <p className="data-chart-eyebrow">PER CONTRACT STATISTICS</p>
                  <h3 className="data-analysis-table-title">
                    Detailed Comparison Between Contracts
                  </h3>
                  <p className="data-chart-subtitle">
                    Explore sentence-level complexity metrics for each uploaded
                    contract.
                  </p>
                </div>

                <span className="data-analysis-table-pill">
                  {data.contracts.length} contracts
                </span>
              </div>

              <div className="data-table-container">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Contract Name</th>
                      <th>Average Words</th>
                      <th>Median Words</th>
                      <th>Sentence Count</th>
                      <th>Shortest</th>
                      <th>Longest</th>
                    </tr>
                  </thead>

                  <tbody>
                    {data.contracts
                      .filter((contract) =>
                        contract.contract_name.toLowerCase().endsWith(".pdf"),
                      )
                      .map((contract) => (
                        <tr key={contract.contract_id}>
                          <td className="contract-cell">
                            <span className="data-analysis-contract-name">
                              {contract.contract_name}
                            </span>
                          </td>
                          <td>{contract.avg_sentence_length}</td>
                          <td>{contract.median_sentence_length}</td>
                          <td>{contract.sentence_count}</td>
                          <td>{contract.min_sentence_length}</td>
                          <td>{contract.max_sentence_length}</td>
                        </tr>
                      ))}

                    {data.contracts.filter((c) =>
                      c.contract_name.toLowerCase().endsWith(".pdf"),
                    ).length === 0 && (
                      <tr>
                        <td colSpan={6} className="data-analysis-empty-state">
                          No contracts were eligible for analysis.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}
      </div>
    </>
  );
}
