"use client";

import { useUpload } from "../contexts/UploadContext";
import { usePromptLab } from "../contexts/PromptLabContext";
import { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import PromptLabProgressBar from "./PromptLabProgressBar";

interface PromptLabContentProps {
  selectedAgentId?: string;
  selectedModelId?: string;
}

interface ParsedAnalysisResult {
  row_number: number;
  contract_name: string;
  sentence: string;
  predicted_label: string;
  analysis: string;
}

interface DownloadUrls {
  csv: string | null;
  excel: string | null;
}

export default function PromptLabContent({
  selectedAgentId: initialAgentId = "agent_plain",
  selectedModelId: initialModelId = "llama3.2:latest",
}: PromptLabContentProps) {
  /** State Management */
  const router = useRouter();
  const {
    selectedDocuments,
    clearSelection,
    uploadFile,
    uploadStatus,
    uploadErrorMessage,
  } = useUpload();
  const { analyseSentence, isAnalysing, error, clearAnalysis } = usePromptLab();
  const [sentence, setSentence] = useState("");
  const [isChatExpanded, setIsChatExpanded] = useState(false);
  const [chatHistory, setChatHistory] = useState<
    Array<{ type: "user" | "assistant"; content: string }>
  >([]);

  // Analysis Results State
  const [showAnalysisResults, setShowAnalysisResults] = useState(false);
  const [analysisResults, setAnalysisResults] = useState<
    ParsedAnalysisResult[]
  >([]);
  const [downloadUrls, setDownloadUrls] = useState<DownloadUrls>({
    csv: null,
    excel: null,
  });

  // Processing State
  const [isAnalysingFile, setIsAnalysingFile] = useState(false);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [isDownloadMenuOpen, setIsDownloadMenuOpen] = useState(false);

  // Progress State
  const [loadingStage, setLoadingStage] = useState<string>("");
  const [progressPercentage, setProgressPercentage] = useState(0);
  const [processedRows, setProcessedRows] = useState(0);
  const [totalRows, setTotalRows] = useState(0);

  // Config State
  const [selectedAgentId, setSelectedAgentId] = useState(initialAgentId);
  const [selectedModelId, setSelectedModelId] = useState(initialModelId);
  const [useCustomPrompt, setUseCustomPrompt] = useState(false);
  const [customPrompt, setCustomPrompt] = useState("");

  // Pagination State
  const [currentPage, setCurrentPage] = useState(1);
  const ITEMS_PER_PAGE = 10;

  // Calculate pagination values
  const totalPages = Math.ceil(analysisResults.length / ITEMS_PER_PAGE);
  const startIndex = (currentPage - 1) * ITEMS_PER_PAGE;
  const endIndex = startIndex + ITEMS_PER_PAGE;
  const paginatedResults = analysisResults.slice(startIndex, endIndex);

  // Reset pagination when analysis results change
  useEffect(() => {
    if (analysisResults.length === 0) {
      setCurrentPage(1);
    }
  }, [analysisResults.length]);

  // Handle click outside for download menu
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      const target = event.target as HTMLElement;
      if (!target.closest(".download-menu-container")) {
        setIsDownloadMenuOpen(false);
      }
    };
    if (isDownloadMenuOpen) {
      document.addEventListener("mousedown", handleClickOutside);
    }
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, [isDownloadMenuOpen]);

  /**
   * CORE STREAMING LOGIC
   * Handles the Server-Sent Events connection and updates state row-by-row
   */
  const processStreamingResponse = async (formData: FormData) => {
    try {
      setAnalysisResults([]); // Clear previous results
      setDownloadUrls({ csv: null, excel: null });
      setProcessedRows(0);
      setTotalRows(0);

      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL}/api/promptlab/analyze-file`,
        {
          method: "POST",
          body: formData,
          // No headers needed, browser sets boundary for FormData
        },
      );

      if (!response.ok) {
        let errorMsg = "Analysis failed";
        try {
          const errorData = await response.json();
          errorMsg = errorData.message || errorMsg;
        } catch {
          errorMsg = `Server error: ${response.status}`;
        }
        throw new Error(errorMsg);
      }

      if (!response.body)
        throw new Error("ReadableStream not supported in this browser.");

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      setLoadingStage("Processing sentences...");

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        buffer += chunk;

        // Split by double newline (SSE standard)
        const lines = buffer.split("\n\n");
        // Keep the last incomplete chunk in the buffer
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (line.trim().startsWith("data:")) {
            const jsonStr = line.replace("data:", "").trim();
            if (!jsonStr) continue;

            try {
              const data = JSON.parse(jsonStr);

              if (data.type === "job_id") {
                // Job started
                console.log("Job ID:", data.job_id);
              } else if (data.type === "progress") {
                // Update progress bar
                const percent = Math.round((data.current / data.total) * 100);
                setProgressPercentage(percent);
                setProcessedRows(data.current);
                setTotalRows(data.total);
                setLoadingStage(`Analyzing...`);

                // Append new result row
                if (data.result && data.result.status === "success") {
                  const newRow: ParsedAnalysisResult = {
                    row_number: data.result.line_order,
                    contract_name: data.result.contract_name || "Unknown",
                    sentence: data.result.sentence,
                    predicted_label: data.result.label,
                    analysis: data.result.rationale,
                  };
                  setAnalysisResults((prev) => [...prev, newRow]);
                  // Show results immediately as they start coming in
                  setShowAnalysisResults(true);
                }
              } else if (data.type === "complete") {
                // Finished
                setLoadingStage("Finalizing...");
                setDownloadUrls({
                  csv: data.csv_download_url,
                  excel: data.excel_download_url,
                });
                setProgressPercentage(100);
                setProcessedRows(totalRows); // Ensure full count shown
              } else if (data.type === "error") {
                throw new Error(data.message || "Stream error");
              }
            } catch (e) {
              console.warn("Failed to parse SSE JSON chunk", e);
            }
          }
        }
      }
    } catch (err) {
      throw err;
    }
  };

  /**
   * Download file from MinIO and analyze it via Streaming
   */
  const handleFileAnalysis = async () => {
    if (selectedDocuments.length === 0) {
      alert("Please select a CSV or Excel file from the Documents folder");
      return;
    }
    if (useCustomPrompt && !customPrompt.trim()) {
      alert(
        "Please enter a custom instruction or switch to predefined agent mode",
      );
      return;
    }

    const selectedDoc = selectedDocuments[0];
    const filename = selectedDoc.filename.toLowerCase();
    if (
      !filename.endsWith(".csv") &&
      !filename.endsWith(".xlsx") &&
      !filename.endsWith(".xls")
    ) {
      alert(
        "Please select a CSV or Excel file. Only these formats are supported for PromptLab analysis.",
      );
      return;
    }

    setIsAnalysingFile(true);
    setAnalysisError(null);
    setProgressPercentage(0);

    try {
      setLoadingStage("Starting analysis...");
      setProgressPercentage(5);

      // 1. Download file content from "Documents" API to pass to PromptLab
      const downloadResponse = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL}/api/files/download/${selectedDoc.id}`,
      );
      if (!downloadResponse.ok) {
        throw new Error("Failed to download file from server");
      }
      const fileBlob = await downloadResponse.blob();
      const file = new File([fileBlob], selectedDoc.filename, {
        type: filename.endsWith(".csv")
          ? "text/csv"
          : "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      });

      // 2. Prepare FormData
      const formData = new FormData();
      formData.append("file", file);
      formData.append("model_id", selectedModelId);
      if (useCustomPrompt) {
        formData.append("custom_prompt", customPrompt.trim());
      } else {
        formData.append("agent_id", selectedAgentId);
      }

      setLoadingStage("Initializing AI model...");
      setProgressPercentage(10);

      // 3. Start Streaming
      await processStreamingResponse(formData);

      setLoadingStage("Complete!");
      await new Promise((resolve) => setTimeout(resolve, 500));
    } catch (err) {
      console.error("Analysis failed:", err);
      setAnalysisError(err instanceof Error ? err.message : "Analysis failed");
      alert(err instanceof Error ? err.message : "Failed to analyze document");
    } finally {
      setIsAnalysingFile(false);
      setLoadingStage("");
      setProgressPercentage(0);
    }
  };

  /**
   * Handle Quick File Upload (Streaming)
   */
  const handleQuickFileUpload = async (
    e: React.ChangeEvent<HTMLInputElement>,
  ) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (useCustomPrompt && !customPrompt.trim()) {
      alert(
        "Please enter a custom instruction or switch to predefined agent mode",
      );
      e.target.value = "";
      return;
    }

    const filename = file.name.toLowerCase();
    if (
      !filename.endsWith(".csv") &&
      !filename.endsWith(".xlsx") &&
      !filename.endsWith(".xls")
    ) {
      alert("Please select a CSV or Excel file");
      e.target.value = "";
      return;
    }

    setIsAnalysingFile(true);
    setAnalysisError(null);
    setShowAnalysisResults(false);
    setProgressPercentage(0);

    try {
      setLoadingStage("Uploading...");
      setProgressPercentage(5);

      const formData = new FormData();
      formData.append("file", file);
      formData.append("model_id", selectedModelId);
      if (useCustomPrompt) {
        formData.append("custom_prompt", customPrompt.trim());
      } else {
        formData.append("agent_id", selectedAgentId);
      }

      setLoadingStage("Initializing Streaming...");
      setProgressPercentage(10);

      await processStreamingResponse(formData);

      setLoadingStage("Complete!");
      await new Promise((resolve) => setTimeout(resolve, 500));
    } catch (err) {
      console.error("Analysis failed:", err);
      setAnalysisError(err instanceof Error ? err.message : "Analysis failed");
      alert(err instanceof Error ? err.message : "Failed to analyze document");
    } finally {
      setIsAnalysingFile(false);
      setLoadingStage("");
      setProgressPercentage(0);
      e.target.value = "";
    }
  };

  /**
   * Handle single sentence analysis
   */
  const handleAnalyseSentence = async () => {
    if (!sentence.trim()) {
      alert("Please enter a sentence to analyse");
      return;
    }

    try {
      const contractName =
        selectedDocuments.length > 0 ? selectedDocuments[0].filename : "";
      const userMessage = { type: "user" as const, content: sentence };
      setChatHistory((prev) => [...prev, userMessage]);

      const result = await analyseSentence(
        sentence,
        contractName,
        selectedAgentId,
        selectedModelId,
      );

      if (result.analysis) {
        const assistantMessage = {
          type: "assistant" as const,
          content: result.analysis,
        };
        setChatHistory((prev) => [...prev, assistantMessage]);
      }

      setSentence("");
      if (!isChatExpanded) {
        setIsChatExpanded(true);
      }
    } catch (err) {
      console.error("Analysis failed:", err);
      const errorMessage = {
        type: "assistant" as const,
        content:
          "Sorry, there was an error analysing your sentence. Please try again.",
      };
      setChatHistory((prev) => [...prev, errorMessage]);
    }
  };

  const handleBackToSelection = () => {
    setShowAnalysisResults(false);
    setAnalysisResults([]);
    setDownloadUrls({ csv: null, excel: null });
    setAnalysisError(null);
    setCurrentPage(1); // Reset pagination
  };

  const handleDownloadCSV = () => {
    if (downloadUrls.csv) {
      window.open(downloadUrls.csv, "_blank");
    } else {
      alert(
        "CSV download is not available yet. Please wait for the process to finish.",
      );
    }
  };

  const handleDownloadExcel = () => {
    if (downloadUrls.excel) {
      window.open(downloadUrls.excel, "_blank");
    } else {
      alert(
        "Excel download is not available yet. Please wait for the process to finish.",
      );
    }
  };

  const handleInputFocus = () => setIsChatExpanded(true);

  const handleCloseChat = () => {
    setIsChatExpanded(false);
    setChatHistory([]);
    clearAnalysis();
  };

  const handleClearSelection = () => {
    clearSelection();
    setShowAnalysisResults(false);
    setAnalysisResults([]);
    setAnalysisError(null);
    setCurrentPage(1); // Reset pagination
  };

  return (
    <main className="main-content">
      <div className="content-container">
        <div className="hero">
          <h1 className="hero-title">PromptLab</h1>
          <p className="hero-description">
            Analyse contract sentences for ambiguity using AI-powered models
          </p>
        </div>

        {/* NEW: Progress Bar placed here. It will appear when isAnalysingFile is true, and stick to the top if the user scrolls. */}
        <PromptLabProgressBar
          isActive={isAnalysingFile}
          stage={loadingStage}
          progress={progressPercentage}
          processedRows={processedRows}
          totalRows={totalRows}
          modelName={selectedModelId}
        />

        {showAnalysisResults ? (
          <div className="analysis-results-section slide-in">
            <div className="analysis-results-header">
              <button
                className="back-to-selection-btn"
                onClick={handleBackToSelection}
                aria-label="Back to selection"
              >
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  height="24px"
                  viewBox="0 -960 960 960"
                  width="24px"
                  fill="#666666"
                >
                  <path d="M400-80 0-480l400-400 56 57-343 343h647v80H113l343 343-56 57Z" />
                </svg>
              </button>
              <h2 className="results-title">Analysis Results</h2>
              <div className="results-actions">
                <div className="download-menu-container">
                  <button
                    className="download-results-btn"
                    onClick={() => setIsDownloadMenuOpen(!isDownloadMenuOpen)}
                    title="Download results"
                  >
                    <svg
                      xmlns="http://www.w3.org/2000/svg"
                      height="30px"
                      viewBox="0 -960 960 960"
                      width="30px"
                      fill="#666666"
                      style={{
                        transform: isDownloadMenuOpen
                          ? "rotate(180deg)"
                          : "rotate(0deg)",
                        transition: "transform 0.2s ease",
                      }}
                    >
                      <path d="M160-80v-80h640v80H160Zm320-160L200-600h160v-280h240v280h160L480-240Zm0-130 116-150h-76v-280h-80v280h-76l116 150Zm0-150Z" />
                    </svg>
                  </button>
                  {isDownloadMenuOpen && (
                    <>
                      <div
                        className="download-menu-backdrop"
                        onClick={() => setIsDownloadMenuOpen(false)}
                      />
                      <div className="download-menu">
                        <button
                          className="download-option"
                          onClick={() => {
                            handleDownloadCSV();
                            setIsDownloadMenuOpen(false);
                          }}
                        >
                          <svg
                            xmlns="http://www.w3.org/2000/svg"
                            height="24px"
                            viewBox="0 -960 960 960"
                            width="24px"
                            fill="#434343"
                          >
                            <path d="M230-360h120v-60H250v-120h100v-60H230q-17 0-28.5 11.5T190-560v160q0 17 11.5 28.5T230-360Zm156 0h120q17 0 28.5-11.5T546-400v-60q0-17-11.5-31.5T506-506h-60v-34h100v-60H426q-17 0-28.5 11.5T386-560v60q0 17 11.5 30.5T426-456h60v36H386v60Zm264 0h60l70-240h-60l-40 138-40-138h-60l70 240ZM160-160q-33 0-56.5-23.5T80-240v-480q0-33 23.5-56.5T160-800h640q33 0 56.5 23.5T880-720v480q0 33-23.5 56.5T800-160H160Zm0-80h640v-480H160v480Zm0 0v-480 480Z" />
                          </svg>
                          Download as CSV
                        </button>
                        <button
                          className="download-option"
                          onClick={() => {
                            handleDownloadExcel();
                            setIsDownloadMenuOpen(false);
                          }}
                        >
                          <svg
                            xmlns="http://www.w3.org/2000/svg"
                            width="24"
                            height="24"
                            fill="currentColor"
                            viewBox="0 0 16 16"
                          >
                            <path
                              fillRule="evenodd"
                              d="M14 4.5V14a2 2 0 0 1-2 2h-1v-1h1a1 1 0 0 0 1-1V4.5h-2A1.5 1.5 0 0 1 9.5 3V1H4a1 1 0 0 0-1 1v9H2V2a2 2 0 0 1 2-2h5.5zM6.472 15.29a1.176 1.176 0 0 1-.111-.449h.765a.578.578 0 0 0 .255.384q.106.073.25.114.143.041.319.041.246 0 .413-.07a.559.559 0 0 0 .255-.193.507.507 0 0 0 .085-.29.387.387 0 0 0-.152-.326q-.152-.12-.463-.193l-.618-.143a1.72 1.72 0 0 1-.539-.214 1.001 1.001 0 0 1-.352-.367 1.068 1.068 0 0 1-.123-.524q0-.366.19-.639.192-.272.528-.422.337-.149.777-.149.456 0 .779.152.326.153.5.41.175.255.2.566h-.75a.56.56 0 0 0-.12-.258.624.624 0 0 0-.248-.181.923.923 0 0 0-.37-.068q-.324 0-.512.152a.472.472 0 0 0-.185.384q0 .18.144.3a.97.97 0 0 0 .406.175l.621.143q.326.075.566.211a.985.985 0 0 1 .375.358q.135.222.135.56 0 .37-.188.656a1.216 1.216 0 0 1-.539.439q-.353.158-.858.158-.381 0-.665-.09a1.42 1.42 0 0 1-.478-.252 1.13 1.13 0 0 1-.29-.375m-3.105-3.626h1.656v.92h-1.656v1.465h-1.15V11.66h2.806v-1.119H2.468v-1.29h2.468v-1.119H1.318v4.526h-1.15v-4.526Z"
                            />
                          </svg>
                          Download as Excel
                        </button>
                      </div>
                    </>
                  )}
                </div>
              </div>
            </div>

            {/* Summary Dashboard */}
            {analysisResults.length > 0 &&
              (() => {
                const totalSentences = analysisResults.length;
                const ambiguousSentences = analysisResults.filter(
                  (r) => r.predicted_label.toLowerCase() === "ambiguous",
                ).length;
                const unambiguousSentences =
                  totalSentences - ambiguousSentences;
                const ambiguityPercentage =
                  totalSentences > 0
                    ? ((ambiguousSentences / totalSentences) * 100).toFixed(1)
                    : "0";

                const radius = 70;
                const circumference = 2 * Math.PI * radius;
                const ambiguousArc =
                  totalSentences > 0
                    ? (ambiguousSentences / totalSentences) * circumference
                    : 0;
                const dashArray = `${ambiguousArc} ${circumference}`;

                const getQualityColor = () => {
                  const percentage = parseFloat(ambiguityPercentage);
                  if (percentage > 50) return "#dc2626";
                  if (percentage > 25) return "#f59e0b";
                  return "#16a34a";
                };
                const qualityColor = getQualityColor();

                return (
                  <div className="summary-dashboard">
                    <h3 className="dashboard-title">
                      Document Quality Summary
                    </h3>
                    <div className="dashboard-content">
                      <div className="chart-container">
                        <svg width="200" height="200" viewBox="0 0 200 200">
                          <circle
                            cx="100"
                            cy="100"
                            r={radius}
                            fill="none"
                            stroke="#e5e7eb"
                            strokeWidth="20"
                          />
                          <circle
                            cx="100"
                            cy="100"
                            r={radius}
                            fill="none"
                            stroke={qualityColor}
                            strokeWidth="20"
                            strokeDasharray={dashArray}
                            strokeLinecap="round"
                            transform="rotate(-90 100 100)"
                            style={{
                              transition:
                                "stroke-dasharray 0.5s ease, stroke 0.5s ease",
                            }}
                          />
                          <text
                            x="100"
                            y="95"
                            textAnchor="middle"
                            fontSize="32"
                            fontWeight="bold"
                            fill="#1f2937"
                          >
                            {ambiguityPercentage}%
                          </text>
                          <text
                            x="100"
                            y="115"
                            textAnchor="middle"
                            fontSize="14"
                            fill="#6b7280"
                          >
                            Ambiguous
                          </text>
                        </svg>
                        <div className="chart-legend">
                          <div className="legend-item">
                            <div
                              className="legend-color"
                              style={{ backgroundColor: qualityColor }}
                            ></div>
                            <span>Ambiguous</span>
                          </div>
                          <div className="legend-item">
                            <div
                              className="legend-color"
                              style={{ backgroundColor: "#e5e7eb" }}
                            ></div>
                            <span>Unambiguous</span>
                          </div>
                        </div>
                      </div>

                      <div className="stats-grid">
                        <div className="stat-card">
                          <div
                            className="stat-icon"
                            style={{
                              backgroundColor: "#eff6ff",
                              color: "#3b82f6",
                            }}
                          >
                            <svg
                              xmlns="http://www.w3.org/2000/svg"
                              height="24px"
                              viewBox="0 -960 960 960"
                              width="24px"
                              fill="currentColor"
                            >
                              <path d="M320-240h320v-80H320v80Zm0-160h320v-80H320v80ZM240-80q-33 0-56.5-23.5T160-160v-640q0-33 23.5-56.5T240-880h320l240 240v480q0 33-23.5 56.5T720-80H240Zm280-520v-200H240v640h480v-440H520ZM240-800v200-200 640-640Z" />
                            </svg>
                          </div>
                          <div className="stat-details">
                            <div className="stat-label">Total Sentences</div>
                            <div className="stat-value">{totalSentences}</div>
                          </div>
                        </div>
                        <div className="stat-card">
                          <div
                            className="stat-icon"
                            style={{
                              backgroundColor: "#fef2f2",
                              color: "#dc2626",
                            }}
                          >
                            <svg
                              xmlns="http://www.w3.org/2000/svg"
                              height="24px"
                              viewBox="0 -960 960 960"
                              width="24px"
                              fill="currentColor"
                            >
                              <path d="M480-280q17 0 28.5-11.5T520-320q0-17-11.5-28.5T480-360q-17 0-28.5 11.5T440-320q0 17 11.5 28.5T480-280Zm-40-160h80v-240h-80v240Zm40 360q-83 0-156-31.5T197-197q-54-54-85.5-127T80-480q0-83 31.5-156T197-763q54-54 127-85.5T480-880q83 0 156 31.5T763-763q54 54 85.5 127T880-480q0 83-31.5 156T763-197q-54 54-127 85.5T480-80Zm0-80q134 0 227-93t93-227q0-134-93-227t-227-93q-134 0-227 93t-93 227q0 134 93 227t227 93Zm0-320Z" />
                            </svg>
                          </div>
                          <div className="stat-details">
                            <div className="stat-label">Ambiguous</div>
                            <div
                              className="stat-value"
                              style={{ color: "#dc2626" }}
                            >
                              {ambiguousSentences}
                            </div>
                          </div>
                        </div>
                        <div className="stat-card">
                          <div
                            className="stat-icon"
                            style={{
                              backgroundColor: "#f0fdf4",
                              color: "#16a34a",
                            }}
                          >
                            <svg
                              xmlns="http://www.w3.org/2000/svg"
                              height="24px"
                              viewBox="0 -960 960 960"
                              width="24px"
                              fill="currentColor"
                            >
                              <path d="m424-296 282-282-56-56-226 226-114-114-56 56 170 170Zm56 216q-83 0-156-31.5T197-197q-54-54-85.5-127T80-480q0-83 31.5-156T197-763q54-54 127-85.5T480-880q83 0 156 31.5T763-763q54 54 85.5 127T880-480q0 83-31.5 156T763-197q-54 54-127 85.5T480-80Zm0-80q134 0 227-93t93-227q0-134-93-227t-227-93q-134 0-227 93t-93 227q0 134 93 227t227 93Zm0-320Z" />
                            </svg>
                          </div>
                          <div className="stat-details">
                            <div className="stat-label">Unambiguous</div>
                            <div
                              className="stat-value"
                              style={{ color: "#16a34a" }}
                            >
                              {unambiguousSentences}
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>

                    <div className="quality-assessment">
                      <div className="assessment-label">Document Quality:</div>
                      <div
                        className="assessment-value"
                        style={{
                          color:
                            parseFloat(ambiguityPercentage) > 50
                              ? "#dc2626"
                              : parseFloat(ambiguityPercentage) > 25
                                ? "#f59e0b"
                                : "#16a34a",
                        }}
                      >
                        {parseFloat(ambiguityPercentage) > 50
                          ? "⚠️  High Ambiguity - Needs Review"
                          : parseFloat(ambiguityPercentage) > 25
                            ? "⚡ Moderate Ambiguity"
                            : "✅ Low Ambiguity - Good Quality"}
                      </div>
                    </div>
                  </div>
                );
              })()}

            {analysisResults.length > 0 ? (
              <>
                <div className="results-table-container">
                  <table className="analysis-table">
                    <thead>
                      <tr>
                        <th className="sentence-column">Contract Sentence</th>
                        <th className="analysis-column">
                          Classification & Rationale
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      {paginatedResults.map((result, index) => (
                        <tr key={startIndex + index} className="analysis-row">
                          <td className="sentence-cell">
                            <div className="sentence-text">
                              {result.sentence}
                            </div>
                          </td>
                          <td className="analysis-cell">
                            {result.predicted_label && (
                              <div
                                style={{
                                  fontWeight: "bold",
                                  marginBottom: "0.5rem",
                                  color:
                                    result.predicted_label.toLowerCase() ===
                                    "ambiguous"
                                      ? "#dc2626"
                                      : "#16a34a",
                                  fontSize: "0.95rem",
                                }}
                              >
                                {result.predicted_label.toUpperCase()}
                              </div>
                            )}
                            <div className="analysis-text">
                              {result.analysis}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Pagination Controls */}
                {totalPages > 1 && (
                  <div
                    className="pagination-controls"
                    style={{
                      display: "flex",
                      justifyContent: "center",
                      alignItems: "center",
                      gap: "0.5rem",
                      padding: "1.5rem 0",
                      marginTop: "1rem",
                      flexWrap: "wrap",
                    }}
                  >
                    <button
                      onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                      disabled={currentPage === 1}
                      style={{
                        padding: "0.5rem 1rem",
                        border: "1px solid #d1d5db",
                        borderRadius: "0.375rem",
                        backgroundColor:
                          currentPage === 1 ? "#f3f4f6" : "white",
                        cursor: currentPage === 1 ? "not-allowed" : "pointer",
                        opacity: currentPage === 1 ? 0.5 : 1,
                        fontSize: "0.875rem",
                        fontWeight: "500",
                      }}
                    >
                      Previous
                    </button>

                    <div
                      style={{
                        display: "flex",
                        gap: "0.25rem",
                        flexWrap: "wrap",
                      }}
                    >
                      {Array.from({ length: totalPages }, (_, i) => i + 1).map(
                        (pageNum) => (
                          <button
                            key={pageNum}
                            onClick={() => setCurrentPage(pageNum)}
                            style={{
                              padding: "0.5rem 0.75rem",
                              border: "1px solid #d1d5db",
                              borderRadius: "0.375rem",
                              backgroundColor:
                                currentPage === pageNum ? "#3b82f6" : "white",
                              color:
                                currentPage === pageNum ? "white" : "#374151",
                              cursor: "pointer",
                              fontWeight:
                                currentPage === pageNum ? "bold" : "normal",
                              fontSize: "0.875rem",
                              minWidth: "2.5rem",
                            }}
                          >
                            {pageNum}
                          </button>
                        ),
                      )}
                    </div>

                    <button
                      onClick={() =>
                        setCurrentPage((p) => Math.min(totalPages, p + 1))
                      }
                      disabled={currentPage === totalPages}
                      style={{
                        padding: "0.5rem 1rem",
                        border: "1px solid #d1d5db",
                        borderRadius: "0.375rem",
                        backgroundColor:
                          currentPage === totalPages ? "#f3f4f6" : "white",
                        cursor:
                          currentPage === totalPages
                            ? "not-allowed"
                            : "pointer",
                        opacity: currentPage === totalPages ? 0.5 : 1,
                        fontSize: "0.875rem",
                        fontWeight: "500",
                      }}
                    >
                      Next
                    </button>

                    <span
                      style={{
                        marginLeft: "1rem",
                        color: "#6b7280",
                        fontSize: "0.875rem",
                      }}
                    >
                      Page {currentPage} of {totalPages} (
                      {analysisResults.length} total results)
                    </span>
                  </div>
                )}

                <div className="results-summary">
                  <p>
                    Showing {startIndex + 1}-
                    {Math.min(endIndex, analysisResults.length)} of{" "}
                    {analysisResults.length} sentence
                    {analysisResults.length !== 1 ? "s" : ""} from your
                    document.
                  </p>
                </div>
              </>
            ) : (
              <div className="empty-results">
                <p>Waiting for analysis results...</p>
              </div>
            )}

            {analysisError && (
              <div
                className="error-message"
                style={{
                  color: "#dc2626",
                  padding: "1rem",
                  marginTop: "1rem",
                  backgroundColor: "#fee2e2",
                  borderRadius: "0.5rem",
                }}
              >
                Error: {analysisError}
              </div>
            )}
          </div>
        ) : selectedDocuments.length === 0 ? (
          <div className="upload-section">
            {/* Configuration Section */}
            <div className="config-section">
              <div className="config-grid">
                <div className="config-field">
                  <label className="config-label">Agent</label>
                  <select
                    value={selectedAgentId}
                    onChange={(e) => setSelectedAgentId(e.target.value)}
                    disabled={useCustomPrompt}
                    className="config-select"
                  >
                    <option value="agent_plain">Plain English</option>
                    <option value="agent_legal">Formal Legal</option>
                    <option value="agent_compliance">Risk-Averse</option>
                    <option value="agent_negotiator">Negotiator</option>
                    <option value="agent_auditor">Auditor</option>
                  </select>
                </div>
                <div className="config-field">
                  <label className="config-label">Model</label>
                  <select
                    value={selectedModelId}
                    onChange={(e) => setSelectedModelId(e.target.value)}
                    className="config-select"
                  >
                    <option value="llama3.2:latest">Llama 3.2</option>
                    <option value="llama3.1:latest">Llama 3.1</option>
                    <option value="gemma2:9b">Gemma 2</option>
                    <option value="mistral:7b">Mistral</option>
                    <option value="qwen2.5:7b">Qwen 2.5</option>
                  </select>
                </div>
              </div>

              <div className="custom-prompt-section">
                <div className="custom-prompt-toggle">
                  <input
                    type="checkbox"
                    id="custom-prompt-toggle"
                    checked={useCustomPrompt}
                    onChange={(e) => setUseCustomPrompt(e.target.checked)}
                  />
                  <label htmlFor="custom-prompt-toggle">
                    Use custom instruction instead
                  </label>
                </div>
                {useCustomPrompt && (
                  <textarea
                    value={customPrompt}
                    onChange={(e) => setCustomPrompt(e.target.value)}
                    placeholder="Enter your custom instructions here... (e.g., Check for compliance issues, identify liability clauses, etc.)"
                    className="custom-prompt-textarea"
                  />
                )}
              </div>
            </div>

            <div className="upload-area">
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
                <p className="upload-title">Quick Analysis</p>
                <p className="upload-subtitle">
                  Upload a CSV or Excel file with extracted contract sentences
                </p>
              </div>
              <input
                type="file"
                id="quick-file-input"
                accept=".csv,.xlsx,.xls"
                onChange={handleQuickFileUpload}
                style={{ display: "none" }}
                disabled={isAnalysingFile}
              />
              <label
                htmlFor="quick-file-input"
                className="upload-button"
                style={{
                  cursor: isAnalysingFile ? "not-allowed" : "pointer",
                  opacity: isAnalysingFile ? 0.6 : 1,
                }}
              >
                {isAnalysingFile ? "Analysing..." : "Choose File"}
              </label>
            </div>

            <div
              style={{
                marginTop: "1.5rem",
                textAlign: "center",
                fontSize: "0.875rem",
                color: "#6b7280",
              }}
            >
              <p>Need to extract sentences from a PDF first?</p>
              <button
                onClick={() => router.push("/")}
                style={{
                  marginTop: "0.5rem",
                  padding: "0.5rem 1rem",
                  backgroundColor: "transparent",
                  border: "1px solid #d1d5db",
                  borderRadius: "0.375rem",
                  cursor: "pointer",
                  color: "#374151",
                }}
              >
                Go to Main Page
              </button>
            </div>
          </div>
        ) : (
          <div className="analysis-section">
            <div className="selected-document-info">
              <div className="selected-document-card">
                <div className="select-document-header">
                  <span className="selected-label">Selected for Analysis</span>
                  <button
                    className="clear-selection-btn"
                    onClick={handleClearSelection}
                    aria-label="Clear Selection"
                  >
                    <svg
                      xmlns="http://www.w3.org/2000/svg"
                      height="25px"
                      viewBox="0 -960 960 960"
                      width="25px"
                      fill="#666666"
                    >
                      <path d="M600-240v-80h160v80H600Zm0-320v-80h280v80H600Zm0 160v-80h240v80H600ZM120-640H80v-80h160v-60h160v60h160v80h-40v360q0 33-23.5 56.5T440-200H200q-33 0-56.5-23.5T120-280v-360Zm80 0v360h240v-360H200Zm0 0v360-360Z" />
                    </svg>
                  </button>
                </div>
                <div className="selected-document-list">
                  {selectedDocuments.map((doc) => (
                    <div key={doc.id} className="selected-document-item">
                      <span className="selected-filename">{doc.filename}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Configuration Section */}
            <div className="config-section">
              <div className="config-grid">
                <div className="config-field">
                  <label className="config-label">Agent</label>
                  <select
                    value={selectedAgentId}
                    onChange={(e) => setSelectedAgentId(e.target.value)}
                    disabled={useCustomPrompt}
                    className="config-select"
                  >
                    <option value="agent_plain">Plain English</option>
                    <option value="agent_legal">Formal Legal</option>
                    <option value="agent_compliance">Risk-Averse</option>
                    <option value="agent_negotiator">Negotiator</option>
                    <option value="agent_auditor">Auditor</option>
                  </select>
                </div>
                <div className="config-field">
                  <label className="config-label">Model</label>
                  <select
                    value={selectedModelId}
                    onChange={(e) => setSelectedModelId(e.target.value)}
                    className="config-select"
                  >
                    <option value="llama3.2:latest">Llama 3.2</option>
                    <option value="llama3.1:latest">Llama 3.1</option>
                    <option value="gemma2:9b">Gemma 2</option>
                    <option value="mistral:7b">Mistral</option>
                    <option value="qwen2.5:7b">Qwen 2.5</option>
                  </select>
                </div>
              </div>

              <div className="custom-prompt-section">
                <div className="custom-prompt-toggle">
                  <input
                    type="checkbox"
                    id="custom-prompt-toggle-2"
                    checked={useCustomPrompt}
                    onChange={(e) => setUseCustomPrompt(e.target.checked)}
                  />
                  <label htmlFor="custom-prompt-toggle-2">
                    Use custom instruction instead
                  </label>
                </div>
                {useCustomPrompt && (
                  <textarea
                    value={customPrompt}
                    onChange={(e) => setCustomPrompt(e.target.value)}
                    placeholder="Enter your custom instructions here... (e.g., Check for compliance issues, identify liability clauses, etc.)"
                    className="custom-prompt-textarea"
                  />
                )}
              </div>
            </div>

            <div className="button-row">
              <button
                className="generate-btn"
                onClick={handleFileAnalysis}
                disabled={isAnalysingFile}
              >
                {isAnalysingFile ? (
                  <>
                    <svg
                      className="spinner"
                      viewBox="0 0 24 24"
                      width="20"
                      height="20"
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
                    Analysing...
                  </>
                ) : (
                  "Analyze for Ambiguity"
                )}
              </button>
            </div>
          </div>
        )}

        {selectedDocuments.length > 0 && !showAnalysisResults && (
          <div
            className={`question-section ${isChatExpanded ? "chat-expanded" : ""}`}
          >
            {isChatExpanded && (
              <div className="chat-interface">
                <div className="chat-header">
                  <h3 className="chat-title">Single Sentence Analysis</h3>
                  <button
                    className="close-chat-btn"
                    onClick={handleCloseChat}
                    aria-label="Close chat"
                  >
                    <svg
                      xmlns="http://www.w3.org/2000/svg"
                      height="24px"
                      viewBox="0 -960 960 960"
                      width="24px"
                      fill="#666666"
                    >
                      <path d="m256-200-56-56 224-224-224-224 56-56 224 224 224-224 56 56-224 224 224 224-56 56-224-224-224 224Z" />
                    </svg>
                  </button>
                </div>

                <div className="chat-config-bar">
                  <div className="chat-config-item">
                    <span className="chat-config-label">Agent:</span>
                    <select
                      value={selectedAgentId}
                      onChange={(e) => setSelectedAgentId(e.target.value)}
                      className="chat-config-select"
                    >
                      <option value="agent_plain">Plain English</option>
                      <option value="agent_legal">Formal Legal</option>
                      <option value="agent_compliance">Risk-Averse</option>
                      <option value="agent_negotiator">Negotiator</option>
                      <option value="agent_auditor">Auditor</option>
                    </select>
                  </div>
                  <div className="chat-config-item">
                    <span className="chat-config-label">Model:</span>
                    <select
                      value={selectedModelId}
                      onChange={(e) => setSelectedModelId(e.target.value)}
                      className="chat-config-select"
                    >
                      <option value="llama3.2:latest">Llama 3.2</option>
                      <option value="llama3.1:latest">Llama 3.1</option>
                      <option value="gemma2:9b">Gemma 2</option>
                      <option value="mistral:7b">Mistral</option>
                      <option value="qwen2.5:7b">Qwen 2.5</option>
                    </select>
                  </div>
                </div>

                <div className="chat-body">
                  {chatHistory.length === 0 ? (
                    <div className="empty-chat">
                      <p>Test individual sentences for ambiguity...</p>
                      <p
                        style={{
                          fontSize: "0.875rem",
                          color: "#6b7280",
                          marginTop: "0.5rem",
                        }}
                      >
                        <strong>Try:</strong> &quot;reasonable notice&quot;,
                        &quot;best efforts&quot;
                      </p>
                    </div>
                  ) : (
                    chatHistory.map((message, index) => (
                      <div
                        key={index}
                        className={`message-row ${message.type}`}
                      >
                        <div className="message-content">{message.content}</div>
                      </div>
                    ))
                  )}
                  {isAnalysing && (
                    <div className="message-row assistant">
                      <div className="message-content loading">
                        <div className="typing-indicator">
                          <span></span>
                          <span></span>
                          <span></span>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}

            <div className="question-input-group">
              <input
                type="text"
                placeholder="Enter a contract sentence to analyze..."
                className="question-input"
                value={sentence}
                onChange={(e) => setSentence(e.target.value)}
                onFocus={handleInputFocus}
                onKeyPress={(e) => {
                  if (e.key === "Enter") {
                    handleAnalyseSentence();
                  }
                }}
                disabled={isAnalysing}
              />
              <button
                className="analyze-button"
                onClick={handleAnalyseSentence}
                disabled={isAnalysing}
              >
                {isAnalysing ? (
                  <svg
                    className="spinner"
                    viewBox="0 0 24 24"
                    width="20"
                    height="20"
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
                ) : (
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    height="20px"
                    viewBox="0 -960 960 960"
                    width="20px"
                    fill="#F3F3F3"
                  >
                    <path d="M120-160v-640l760 320-760 320Zm80-120 474-200-474-200v140l240 60-240 60v140Zm0 0v-400 400Z" />
                  </svg>
                )}
              </button>
            </div>
            {error && (
              <div
                style={{
                  color: "red",
                  marginTop: "0.5rem",
                  textAlign: "center",
                }}
              >
                Error: {error}
              </div>
            )}
          </div>
        )}
      </div>
    </main>
  );
}
