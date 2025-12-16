"use client";

import { useState, ChangeEvent, useRef, useEffect } from "react";
import "./evaluation.css";
import EvaluationResultsTable, {
  EvaluationRow,
} from "./EvaluationResultsTable";
import ChatBox from "./ChatBox";
import { UploadedDocument, useUpload } from "../contexts/UploadContext";
import EvalDownloadMenu from "./EvalDownloadMenu";
import EvaluationProgressBar from "./EvaluationProgressBar";

type UploadStatus = "idle" | "uploading" | "processing" | "success" | "error";

export default function EvaluationUploadBox() {
  const {
    uploadedDocuments,
    selectDocument,
    clearSelection,
    refreshDocuments,
    setUploadedFileObject,
    customCriteria,
    setCustomCriteria,
  } = useUpload();

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [status, setStatus] = useState<UploadStatus>("idle");
  const [errorMessage, setErrorMessage] = useState("");
  const [view, setView] = useState<"upload" | "uploaded" | "analysis">(
    "upload",
  );
  const [fadeOut, setFadeOut] = useState(false);
  const [showHeader, setShowHeader] = useState(true);

  const [results, setResults] = useState<EvaluationRow[]>([]);
  const [customResults, setCustomResults] = useState<any[] | null>(null);

  // Loading state variables
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [loadingStage, setLoadingStage] = useState<string>("");
  const [progressPercentage, setProgressPercentage] = useState(0);
  const [currentModel, setCurrentModel] = useState<string>("");
  const [modelProgress, setModelProgress] = useState<{
    current: number;
    total: number;
  }>({ current: 0, total: 0 });

  // Model names for table headers
  const [modelNames, setModelNames] = useState<string[]>([]);

  // Current page for live results
  const [currentPage, setCurrentPage] = useState(1);
  const rowsPerPage = 10;

  const handleFileSelect = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!/\.csv$/i.test(file.name) && !/\.xlsx$/i.test(file.name)) {
      setErrorMessage("Please select a CSV or XLSX file for evaluation.");
      return;
    }
    setErrorMessage("");
    setSelectedFile(file);
    setUploadedFileObject(file);
    setView("uploaded");
    setCustomCriteria([]);
  };

  const handleAnalyse = async () => {
    if (!selectedFile) return;

    // Transition to analysis view immediately
    setFadeOut(true);
    setTimeout(() => {
      setShowHeader(false);
      setView("analysis");
      setFadeOut(false);
    }, 300);

    setStatus("processing");
    setIsEvaluating(true);
    setLoadingStage("Initializing upload...");
    setProgressPercentage(0);
    setCurrentModel("");
    setModelProgress({ current: 0, total: 0 });
    setResults([]);
    setModelNames([]);
    setCurrentPage(1);

    const formData = new FormData();
    formData.append("file", selectedFile);
    if (customCriteria && customCriteria.length > 0) {
      formData.append("custom_criteria", JSON.stringify(customCriteria));
    }

    const BASE_URL =
      process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ||
      "http://localhost:5001";

    try {
      const response = await fetch(`${BASE_URL}/api/evaluation/evaluate`, {
        method: "POST",
        body: formData,
        headers: {
          Accept: "text/event-stream",
        },
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Server error (${response.status}): ${errorText}`);
      }

      if (!response.body)
        throw new Error("ReadableStream not supported in this browser.");

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      // Stream reading loop
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        buffer += chunk;

        const parts = buffer.split("\n\n");
        buffer = parts.pop() || "";

        for (const part of parts) {
          const line = part.trim();
          if (!line.startsWith("data: ")) continue;

          try {
            const jsonStr = line.substring(6);
            const data = JSON.parse(jsonStr);
            handleStreamEvent(data);
          } catch (e) {
            console.warn("Failed to parse stream chunk:", line);
          }
        }
      }
    } catch (err: any) {
      console.error(err);
      setErrorMessage(err.message || "Evaluation failed");
      setStatus("error");
      setIsEvaluating(false);
    }
  };

  const handleStreamEvent = async (data: any) => {
    if (data.type === "job_id") {
      setLoadingStage(`Job Started (ID: ${data.job_id.substring(0, 8)}...)`);
      setModelProgress({ current: 0, total: data.total_models || 3 });
    } else if (data.type === "row_result") {
      // NEW: Handle individual row results as they stream in
      updateResultsWithNewRow(data);
    } else if (data.type === "progress") {
      const percent = Math.round((data.current / data.total) * 100);
      setProgressPercentage(percent);

      setCurrentModel(data.current_model || "");
      setModelProgress({
        current: data.model_index || 0,
        total: data.total_models || 3,
      });

      setLoadingStage(
        `Model ${data.model_index}/${data.total_models} (${data.current_model}): Row ${data.row}/${data.total_rows}`,
      );
    } else if (data.type === "complete") {
      setProgressPercentage(100);
      setLoadingStage("Complete!");

      await finalizeSuccess(data);
    } else if (data.type === "error") {
      throw new Error(data.message || "Stream reported an error");
    }
  };

  const updateResultsWithNewRow = (rowData: any) => {
    setResults((prevResults) => {
      const newResults = [...prevResults];

      // Find or create the row
      let row = newResults[rowData.row_index];

      if (!row) {
        // Create new row with all models set to NULL (pending)
        row = {
          sentence: rowData.sentence,
          classification: rowData.classification,
          model1: null,
          model2: null,
          model3: null,
          model1Name: "",
          model2Name: "",
          model3Name: "",
        };
        newResults[rowData.row_index] = row;
      }

      // Update the specific model column
      const modelIndex = rowData.model_index;
      const modelKey = `model${modelIndex + 1}` as keyof EvaluationRow;
      const modelNameKey = `model${modelIndex + 1}Name` as keyof EvaluationRow;

      (row as any)[modelKey] = rowData.predicted_class_evaluation;
      (row as any)[modelNameKey] = rowData.model_name;

      // Track model names
      if (!modelNames.includes(rowData.model_name)) {
        setModelNames((prev) => [...prev, rowData.model_name]);
      }

      return newResults;
    });
  };

  const finalizeSuccess = async (completeData: any) => {
    // Add "Fake" Document to Context
    const fakeDoc: UploadedDocument = {
      id: Date.now().toString(),
      filename: selectedFile?.name || "evaluation.csv",
      uploadDate: new Date().toISOString(),
      status: "Complete",
      size: selectedFile
        ? `${(selectedFile.size / (1024 * 1024)).toFixed(1)} MB`
        : "0 MB",
    };

    uploadedDocuments.push(fakeDoc);
    clearSelection();
    selectDocument(fakeDoc);

    // Brief pause
    await new Promise((resolve) => setTimeout(resolve, 800));
    setStatus("success");
    setIsEvaluating(false);

    // Refresh file list
    try {
      await refreshDocuments();
    } catch (e) {
      console.log("Refresh warning:", e);
    }
  };

  const handleBack = () => {
    setFadeOut(true);
    setTimeout(() => {
      setView("upload");
      setShowHeader(true);
      setFadeOut(false);
      setSelectedFile(null);
      setResults([]);
      setCustomResults(null);
      setStatus("idle");
      setUploadedFileObject(null);
      setCustomCriteria([]);
      setProgressPercentage(0);
      setCurrentModel("");
      setModelProgress({ current: 0, total: 0 });
      setIsEvaluating(false);
    }, 400);
  };

  const handleReplaceFile = () => {
    setView("upload");
    setSelectedFile(null);
    setResults([]);
    setCustomResults(null);
    setStatus("idle");
    setUploadedFileObject(null);
    setCustomCriteria([]);
    setProgressPercentage(0);
    setCurrentModel("");
    setModelProgress({ current: 0, total: 0 });
    setIsEvaluating(false);
  };

  // Auto-scroll to latest results
  useEffect(() => {
    if (isEvaluating && results.length > 0) {
      // Calculate which page the latest result is on
      const latestPage = Math.ceil(results.length / rowsPerPage);
      setCurrentPage(latestPage);
    }
  }, [results.length, isEvaluating]);

  return (
    <main className="main-content">
      <div className="eval-container">
        <div className="eval-hero">
          {/* Upload Header */}
          {showHeader && (view === "upload" || view === "uploaded") && (
            <div className={`hero-header ${fadeOut ? "fade-out" : "fade-in"}`}>
              <h1 className="hero-title">Evaluation Lab</h1>
              <p className="hero-description">
                Compare Prompt Lab result with multiple models for accuracy and
                certainty.
              </p>
            </div>
          )}

          {/* Back Button */}
          {view !== "upload" && !isEvaluating && (
            <button
              className="back-arrow-btn"
              onClick={handleBack}
              aria-label="Back"
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                fill="none"
                viewBox="0 0 24 24"
                strokeWidth={2}
                stroke="currentColor"
                className="arrow-icon"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M15 19l-7-7 7-7"
                />
              </svg>
            </button>
          )}

          {/* Upload View */}
          {view === "upload" && (
            <div
              className={`upload-section ${fadeOut ? "fade-out" : "fade-in"}`}
            >
              <div className="evaluation-upload-area">
                <svg
                  className="upload-icon"
                  stroke="currentColor"
                  fill="none"
                  viewBox="0 0 48 48"
                >
                  <path
                    d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>

                <div>
                  <p className="upload-title">Evaluate Analysis</p>
                  <p className="upload-subtitle">
                    {selectedFile
                      ? selectedFile.name
                      : "Drag or click to browse to your CSV/XLSX"}
                  </p>
                </div>

                <input
                  type="file"
                  id="file-input"
                  accept=".csv, .xlsx"
                  onChange={handleFileSelect}
                  style={{ display: "none" }}
                />
                <label htmlFor="file-input" className="upload-button">
                  Choose File
                </label>

                {errorMessage && <p className="error-text">{errorMessage}</p>}
              </div>
            </div>
          )}

          {/* Uploaded View */}
          {view === "uploaded" && selectedFile && (
            <div
              className={`uploaded-section ${fadeOut ? "fade-out" : "fade-in"}`}
            >
              <div className="selected-document-info">
                <div className="selected-document-card">
                  <div className="select-document-header">
                    <span className="selected-label">
                      Uploaded for Evaluation
                    </span>
                    <button
                      className="clear-selection-btn"
                      onClick={handleReplaceFile}
                      aria-label="Replace File"
                    >
                      <svg
                        xmlns="http://www.w3.org/2000/svg"
                        height="25px"
                        viewBox="0 -960 960 960"
                        width="25px"
                        fill="currentColor"
                      >
                        <path d="M600-240v-80h160v80H600Zm0-320v-80h280v80H600Zm0 160v-80h240v80H600ZM120-640H80v-80h160v-60h160v60h160v80h-40v360q0 33-23.5 56.5T440-200H200q-33 0-56.5-23.5T120-280v-360Zm80 0v360h240v-360H200Zm0 0v360-360Z" />
                      </svg>
                    </button>
                  </div>
                  <div className="selected-document-list">
                    <div className="selected-document-item">
                      <span className="selected-filename">
                        {selectedFile.name}
                      </span>
                      <span className="selected-document-size">
                        {(selectedFile.size / (1024 * 1024)).toFixed(1)} MB
                      </span>
                    </div>
                  </div>
                </div>
              </div>

              <ChatBox
                isDisabled={status === "uploading" || status === "processing"}
              />

              <div className="button-row">
                <button
                  className="analyse-btn"
                  onClick={handleAnalyse}
                  disabled={isEvaluating}
                >
                  Generate Evaluation
                </button>
              </div>
            </div>
          )}

          {/* Analysis View - WITH LIVE RESULTS */}
          {view === "analysis" && (
            <div
              className={`report-section ${fadeOut ? "fade-out" : "fade-in"}`}
            >
              {/* Header */}
              <div className="analysis-header">
                <div className="text-block">
                  <h2 className="hero-title">
                    {isEvaluating
                      ? "Evaluation in Progress..."
                      : "Evaluation Analysis"}
                  </h2>
                  <p className="hero-description">
                    {isEvaluating
                      ? "Results are streaming in real-time below"
                      : "Download to see custom criteria evaluation result."}
                  </p>
                </div>

                {!isEvaluating && <EvalDownloadMenu />}
              </div>

              {/* Progress Bar (persistent, not overlay) */}
              <EvaluationProgressBar
                isActive={isEvaluating}
                stage={loadingStage}
                progress={progressPercentage}
                currentModel={currentModel}
                modelProgress={modelProgress}
              />

              {/* Live Results Table */}
              {results.length > 0 && (
                <EvaluationResultsTable
                  results={results}
                  currentPage={currentPage}
                  setCurrentPage={setCurrentPage}
                  rowsPerPage={rowsPerPage}
                  isStreaming={isEvaluating}
                />
              )}

              {results.length === 0 && isEvaluating && (
                <div className="waiting-message">
                  <p>Waiting for first results...</p>
                </div>
              )}

              {customResults && customResults.length > 0 && (
                <>
                  <h3 className="criteria-section-title">
                    Optional Evaluation Criteria
                  </h3>
                  <EvaluationResultsTable results={customResults} />
                </>
              )}
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
