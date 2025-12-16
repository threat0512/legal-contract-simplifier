"use client";

import { useState } from "react";
import "./evaluationTable.css";

export interface EvaluationRow {
  sentence: string;
  classification: string;
  model1: boolean | null;
  model2: boolean | null;
  model3: boolean | null;
  model1Name?: string;
  model2Name?: string;
  model3Name?: string;
}

interface EvaluationResultsTableProps {
  results: EvaluationRow[];
  currentPage?: number;
  setCurrentPage?: (page: number) => void;
  rowsPerPage?: number;
  isStreaming?: boolean;
}

export default function EvaluationResultsTable({
  results,
  currentPage: externalPage,
  setCurrentPage: setExternalPage,
  rowsPerPage = 10,
  isStreaming = false,
}: EvaluationResultsTableProps) {
  const [internalPage, setInternalPage] = useState(1);

  const currentPage = externalPage !== undefined ? externalPage : internalPage;
  const setCurrentPage = setExternalPage || setInternalPage;

  const indexOfLastRow = currentPage * rowsPerPage;
  const indexOfFirstRow = indexOfLastRow - rowsPerPage;
  const currentRows = results.slice(indexOfFirstRow, indexOfLastRow);
  const totalPages = Math.ceil(results.length / rowsPerPage);

  const getBadgeClass = (classification: string) => {
    if (!classification) return "badge unknown";
    const type = classification.toLowerCase();
    if (type === "non-ambiguous" || type === "unambiguous")
      return "badge non-ambiguous";
    if (type === "ambiguous") return "badge ambiguous";
    return "badge unknown";
  };

  const getIcon = (value: boolean | null | undefined) => {
    // Pending state: show grey circle with CSS dot (no emoji)
    if (value === null || value === undefined) {
      return <span className="icon-circle icon-pending"></span>;
    }
    // Evaluated: show tick or cross
    return value ? (
      <span className="icon-circle icon-true">✓</span>
    ) : (
      <span className="icon-circle icon-false">✕</span>
    );
  };

  const m1Name = results[0]?.model1Name || "Model 1";
  const m2Name = results[0]?.model2Name || "Model 2";
  const m3Name = results[0]?.model3Name || "Model 3";

  return (
    <div className="results-table-container">
      {isStreaming && (
        <div className="streaming-badge">
          <span className="pulse-dot"></span>
          Live Results
        </div>
      )}

      <table className="results-table">
        <thead>
          <tr>
            <th>Original Sentence</th>
            <th>Classification</th>
            <th title={m1Name}>{m1Name}</th>
            <th title={m2Name}>{m2Name}</th>
            <th title={m3Name}>{m3Name}</th>
          </tr>
        </thead>
        <tbody>
          {currentRows.map((row, index) => (
            <tr
              key={indexOfFirstRow + index}
              className={`results-row ${isStreaming ? "streaming-row" : ""}`}
            >
              <td className="col-sentence" title={row.sentence}>
                {row.sentence}
              </td>
              <td className="col-classification">
                <span className={getBadgeClass(row.classification)}>
                  {row.classification}
                </span>
              </td>
              <td className="col-model">{getIcon(row.model1)}</td>
              <td className="col-model">{getIcon(row.model2)}</td>
              <td className="col-model">{getIcon(row.model3)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      {/* Pagination - Matches PromptLab Style */}
      {totalPages > 1 && (
        <div className="pagination-controls">
          <button
            onClick={() => setCurrentPage(Math.max(1, currentPage - 1))}
            disabled={currentPage === 1}
          >
            Previous
          </button>

          <div className="page-numbers">
            {Array.from({ length: totalPages }, (_, i) => i + 1).map(
              (pageNum) => (
                <button
                  key={pageNum}
                  onClick={() => setCurrentPage(pageNum)}
                  className={`page-number-btn ${currentPage === pageNum ? "active" : ""}`}
                >
                  {pageNum}
                </button>
              ),
            )}
          </div>

          <button
            onClick={() =>
              setCurrentPage(Math.min(totalPages, currentPage + 1))
            }
            disabled={currentPage === totalPages}
          >
            Next
          </button>

          <span className="pagination-info">
            Page {currentPage} of {totalPages} ({results.length} total results)
          </span>
        </div>
      )}
    </div>
  );
}
