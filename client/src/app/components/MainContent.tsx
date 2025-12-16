"use client";

import { useUpload } from "../contexts/UploadContext";
import { usePromptLab } from "../contexts/PromptLabContext";
import { useRouter } from "next/navigation";
import { useState, useEffect } from "react";

interface MainContentProps {
  selectedAgentId?: string;
  selectedModelId?: string;
}

export default function MainContent({
  selectedAgentId = "agent_plain",
  selectedModelId = "llama3.2:latest",
}: MainContentProps) {
  /*-- State Management --*/
  const router = useRouter();
  const {
    selectedDocuments,
    clearSelection,
    uploadFile,
    uploadStatus,
    uploadErrorMessage,
    preferredDownloadFormat,
    setPreferredDownloadFormat,
  } = useUpload();
  const { analyseSentence, isAnalysing, error, clearAnalysis } = usePromptLab();
  const [sentence, setSentence] = useState("");
  const [isChatExpanded, setIsChatExpanded] = useState(false);
  const [chatHistory, setChatHistory] = useState<
    Array<{ type: "user" | "assistant"; content: string }>
  >([]);

  // Add loading state variables
  const [isUploading, setIsUploading] = useState(false);
  const [loadingStage, setLoadingStage] = useState<string>("");
  const [progressPercentage, setProgressPercentage] = useState(0);

  const agentId = selectedAgentId;
  const modelId = selectedModelId;

  // Monitor upload status from context
  useEffect(() => {
    if (uploadStatus === "getting_url") {
      setIsUploading(true);
      setLoadingStage("Preparing upload...");
      setProgressPercentage(10);
    } else if (uploadStatus === "uploading") {
      setLoadingStage("Uploading file...");
      setProgressPercentage(40);
    } else if (uploadStatus === "confirming") {
      setLoadingStage("Processing document...");
      setProgressPercentage(70);
    } else if (uploadStatus === "success") {
      setLoadingStage("Parsing to CSV...");
      setProgressPercentage(90);

      // Complete after a short delay
      setTimeout(() => {
        setProgressPercentage(100);
        setLoadingStage("Complete!");
        setTimeout(() => {
          setIsUploading(false);
          setLoadingStage("");
          setProgressPercentage(0);
        }, 500);
      }, 1000);
    } else if (uploadStatus === "error") {
      setIsUploading(false);
      setLoadingStage("");
      setProgressPercentage(0);
    } else if (uploadStatus === "idle") {
      setIsUploading(false);
      setLoadingStage("");
      setProgressPercentage(0);
    }
  }, [uploadStatus]);

  /*-- Handlers --*/
  const handleMainButton = () => {
    if (selectedDocuments.length > 0) {
      console.log(
        `Generating analysis for ${selectedDocuments.length} documents`,
      );
      router.push("/promptlab");
    } else {
      console.log("Opening document list...");
      alert(
        'Please click on the "Documents" folder in the sidebar to select documents for analysis.',
      );
    }
  };

  const handleAnalyseSentence = async () => {
    if (!sentence.trim()) {
      alert("Please enter a sentence to analyse");
      return;
    }

    try {
      const contractName =
        selectedDocuments.length > 0 ? selectedDocuments[0].filename : "";

      const userMessage = {
        type: "user" as const,
        content: sentence,
      };
      setChatHistory((prev) => [...prev, userMessage]);

      const result = await analyseSentence(
        sentence,
        contractName,
        agentId,
        modelId,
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
          "Sorry, there was an error analyzing your sentence. Please try again.",
      };
      setChatHistory((prev) => [...prev, errorMessage]);
    }
  };

  const handleInputFocus = () => {
    setIsChatExpanded(true);
  };

  const handleCloseChat = () => {
    setIsChatExpanded(false);
    setChatHistory([]);
    clearAnalysis();
  };

  const handleClearSelection = () => {
    clearSelection();
  };

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Validate file type
    const validTypes = [".pdf", ".zip"];
    const fileExtension = file.name
      .substring(file.name.lastIndexOf("."))
      .toLowerCase();

    if (!validTypes.includes(fileExtension)) {
      alert("Please select a PDF or ZIP file");
      e.target.value = "";
      return;
    }

    try {
      await uploadFile(file);
    } catch (err) {
      console.error("Upload failed:", err);
    }

    // Reset input
    e.target.value = "";
  };

  // Drag and drop handlers
  const [isDragging, setIsDragging] = useState(false);

  const handleDragEnter = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
  };

  const handleDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);

    const files = e.dataTransfer.files;
    if (files && files.length > 0) {
      const file = files[0];

      // Validate file type
      const validTypes = [".pdf", ".zip"];
      const fileExtension = file.name
        .substring(file.name.lastIndexOf("."))
        .toLowerCase();

      if (!validTypes.includes(fileExtension)) {
        alert("Please select a PDF or ZIP file");
        return;
      }

      try {
        await uploadFile(file);
      } catch (err) {
        console.error("Upload failed:", err);
      }
    }
  };

  return (
    <main className="main-content">
      {/* Loading Overlay */}
      {isUploading && (
        <div className="loading-overlay">
          <div className="loading-modal">
            <div className="loading-content">
              {/* Spinner */}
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

              {/* Loading Stage */}
              <div className="loading-stage">{loadingStage}</div>

              {/* Progress Bar */}
              <div className="progress-bar-container">
                <div
                  className="progress-bar-fill"
                  style={{ width: `${progressPercentage}%` }}
                />
              </div>
              <div className="progress-percentage">{progressPercentage}%</div>

              {/* Message */}
              <p className="loading-message">
                {uploadErrorMessage || "Processing your document..."}
              </p>
            </div>
          </div>
        </div>
      )}

      <div className="content-container">
        {/* Hero section */}
        <div className="hero">
          {selectedDocuments.length === 0 ? (
            <>
              {/* Animated Background */}
              <div className="hero-background">
                <div className="lava-lamp">
                  <div className="blob blob-1"></div>
                  <div className="blob blob-2"></div>
                  <div className="blob blob-3"></div>
                  <div className="blob blob-4"></div>
                  <div className="blob blob-5"></div>
                </div>
                <div className="gradient-overlay"></div>
              </div>

              {/* Hero Content */}
              <div className="hero-content">
                <div className="hero-badge">
                  <svg
                    className="sparkle"
                    viewBox="0 0 24 24"
                    fill="currentColor"
                  >
                    <path d="M12 0L14.59 8.41L23 11L14.59 13.59L12 22L9.41 13.59L1 11L9.41 8.41L12 0Z" />
                  </svg>
                  <span>AI-Powered Contract Analysis</span>
                  <svg
                    className="sparkle"
                    viewBox="0 0 24 24"
                    fill="currentColor"
                  >
                    <path d="M12 0L14.59 8.41L23 11L14.59 13.59L12 22L9.41 13.59L1 11L9.41 8.41L12 0Z" />
                  </svg>
                </div>

                <h1 className="hero-title">
                  <span className="title-line">Analyse Contract</span>
                  <span className="title-line">
                    <span className="gradient-text">Ambiguity</span>
                  </span>
                  <span className="title-line">with Precision AI</span>
                </h1>

                <p className="hero-description">
                  Analyse complex legal documents for ambiguous jargon. Our AI
                  automatically identifies ambiguous clauses with
                  straightforward justification, helps you make confident
                  decisions—no law degree required.
                </p>

                {/* Feature Cards with Individual Lava Lamps */}
                <div className="feature-cards-container">
                  {/* Card 1: File Parsing */}
                  <div className="feature-card">
                    <div className="card-lava-lamp">
                      <div className="card-blob card-blob-1"></div>
                      <div className="card-blob card-blob-2"></div>
                    </div>
                    <div className="card-content">
                      <div className="card-icon">
                        <svg
                          xmlns="http://www.w3.org/2000/svg"
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="2"
                        >
                          <path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.87a3.37 3.37 0 0 0-.94-2.61c3.14-.35 6.44-1.54 6.44-7A5.44 5.44 0 0 0 20 4.77 5.07 5.07 0 0 0 19.91 1S18.73.65 16 2.48a13.38 13.38 0 0 0-7 0C6.27.65 5.09 1 5.09 1A5.07 5.07 0 0 0 5 4.77a5.44 5.44 0 0 0-1.5 3.78c0 5.42 3.3 6.61 6.44 7A3.37 3.37 0 0 0 9 18.13V22" />
                        </svg>
                      </div>
                      <h3 className="card-title">File Parsing</h3>
                      <p className="card-description">
                        Upload any PDF or ZIP contract and export it into CSV or
                        Excel file format.
                      </p>
                      <ul className="card-features">
                        <li>
                          <svg
                            className="check-icon"
                            viewBox="0 0 20 20"
                            fill="currentColor"
                          >
                            <path
                              fillRule="evenodd"
                              d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                              clipRule="evenodd"
                            />
                          </svg>
                          <span>PDF & ZIP support</span>
                        </li>
                        <li>
                          <svg
                            className="check-icon"
                            viewBox="0 0 20 20"
                            fill="currentColor"
                          >
                            <path
                              fillRule="evenodd"
                              d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                              clipRule="evenodd"
                            />
                          </svg>
                          <span>Instant results</span>
                        </li>
                        <li>
                          <svg
                            className="check-icon"
                            viewBox="0 0 20 20"
                            fill="currentColor"
                          >
                            <path
                              fillRule="evenodd"
                              d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                              clipRule="evenodd"
                            />
                          </svg>
                          <span>Multiple file support</span>
                        </li>
                      </ul>
                    </div>
                  </div>

                  {/* Card 2: Prompt Lab */}
                  <div className="feature-card">
                    <div className="card-lava-lamp">
                      <div className="card-blob card-blob-3"></div>
                      <div className="card-blob card-blob-4"></div>
                    </div>
                    <div className="card-content">
                      <div className="card-icon">
                        <svg
                          xmlns="http://www.w3.org/2000/svg"
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="2"
                        >
                          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                        </svg>
                      </div>
                      <h3 className="card-title">Plain English</h3>
                      <p className="card-description">
                        Get clear explanations of ambiguous clauses without
                        legal jargon or complexity
                      </p>
                      <ul className="card-features">
                        <li>
                          <svg
                            className="check-icon"
                            viewBox="0 0 20 20"
                            fill="currentColor"
                          >
                            <path
                              fillRule="evenodd"
                              d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                              clipRule="evenodd"
                            />
                          </svg>
                          <span>No legal expertise needed</span>
                        </li>
                        <li>
                          <svg
                            className="check-icon"
                            viewBox="0 0 20 20"
                            fill="currentColor"
                          >
                            <path
                              fillRule="evenodd"
                              d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                              clipRule="evenodd"
                            />
                          </svg>
                          <span>AI-powered insights</span>
                        </li>
                        <li>
                          <svg
                            className="check-icon"
                            viewBox="0 0 20 20"
                            fill="currentColor"
                          >
                            <path
                              fillRule="evenodd"
                              d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                              clipRule="evenodd"
                            />
                          </svg>
                          <span>Context-aware analysis</span>
                        </li>
                      </ul>
                    </div>
                  </div>

                  {/* Card 3: Evaluation Lab */}
                  <div className="feature-card">
                    <div className="card-lava-lamp">
                      <div className="card-blob card-blob-5"></div>
                      <div className="card-blob card-blob-6"></div>
                    </div>
                    <div className="card-content">
                      <div className="card-icon">
                        <svg
                          xmlns="http://www.w3.org/2000/svg"
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="2"
                        >
                          <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
                        </svg>
                      </div>
                      <h3 className="card-title">Evaluation Lab</h3>
                      <p className="card-description">
                        Test your classifications against multiple AI models for
                        comprehensive quality assessment
                      </p>
                      <ul className="card-features">
                        <li>
                          <svg
                            className="check-icon"
                            viewBox="0 0 20 20"
                            fill="currentColor"
                          >
                            <path
                              fillRule="evenodd"
                              d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                              clipRule="evenodd"
                            />
                          </svg>
                          <span>Multi-model validation</span>
                        </li>
                        <li>
                          <svg
                            className="check-icon"
                            viewBox="0 0 20 20"
                            fill="currentColor"
                          >
                            <path
                              fillRule="evenodd"
                              d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                              clipRule="evenodd"
                            />
                          </svg>
                          <span>Custom criteria</span>
                        </li>
                        <li>
                          <svg
                            className="check-icon"
                            viewBox="0 0 20 20"
                            fill="currentColor"
                          >
                            <path
                              fillRule="evenodd"
                              d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                              clipRule="evenodd"
                            />
                          </svg>
                          <span>Detailed reports</span>
                        </li>
                      </ul>
                    </div>
                  </div>

                  {/* Card 4: Data Analysis - NEW */}
                  <div className="feature-card">
                    <div className="card-lava-lamp">
                      <div className="card-blob card-blob-7"></div>
                      <div className="card-blob card-blob-8"></div>
                    </div>
                    <div className="card-content">
                      <div className="card-icon">
                        <svg
                          xmlns="http://www.w3.org/2000/svg"
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="2"
                        >
                          <line x1="12" y1="20" x2="12" y2="10" />
                          <line x1="18" y1="20" x2="18" y2="4" />
                          <line x1="6" y1="20" x2="6" y2="16" />
                        </svg>
                      </div>
                      <h3 className="card-title">Data Analysis</h3>
                      <p className="card-description">
                        Visualize contract complexity through interactive charts
                        and statistical insights
                      </p>
                      <ul className="card-features">
                        <li>
                          <svg
                            className="check-icon"
                            viewBox="0 0 20 20"
                            fill="currentColor"
                          >
                            <path
                              fillRule="evenodd"
                              d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                              clipRule="evenodd"
                            />
                          </svg>
                          <span>Sentence length distribution</span>
                        </li>
                        <li>
                          <svg
                            className="check-icon"
                            viewBox="0 0 20 20"
                            fill="currentColor"
                          >
                            <path
                              fillRule="evenodd"
                              d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                              clipRule="evenodd"
                            />
                          </svg>
                          <span>Complexity insights</span>
                        </li>
                        <li>
                          <svg
                            className="check-icon"
                            viewBox="0 0 20 20"
                            fill="currentColor"
                          >
                            <path
                              fillRule="evenodd"
                              d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                              clipRule="evenodd"
                            />
                          </svg>
                          <span>Export as PNG</span>
                        </li>
                      </ul>
                    </div>
                  </div>
                </div>

                {/* CTA Section */}
                <div className="hero-cta">
                  <p className="cta-text">Ready to get started?</p>
                  <div className="cta-arrow">
                    <svg
                      xmlns="http://www.w3.org/2000/svg"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                    >
                      <path d="M12 5v14M19 12l-7 7-7-7" />
                    </svg>
                  </div>
                </div>
              </div>
            </>
          ) : (
            <>
              <h1 className="hero-title">Prompt Lab</h1>
              <p className="hero-description">
                Ready to analyse {selectedDocuments.length} document
                {selectedDocuments.length !== 1 ? "s" : ""}
              </p>
            </>
          )}

          {/* Upload Section */}
          {selectedDocuments.length === 0 ? (
            <div className="upload-section">
              <div
                className={`upload-area ${isDragging ? "drag-over" : ""}`}
                onDragEnter={handleDragEnter}
                onDragLeave={handleDragLeave}
                onDragOver={handleDragOver}
                onDrop={handleDrop}
              >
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
                  <p className="upload-title">Upload your contract</p>
                  <p className="upload-subtitle">
                    Drag and drop your file here, or click to browse
                  </p>
                </div>

                {/* Hidden file input */}
                <input
                  type="file"
                  id="file-input"
                  accept=".pdf,.zip"
                  onChange={handleFileSelect}
                  style={{ display: "none" }}
                  disabled={isUploading}
                />

                {/* Output format selector */}
                <div className="format-selector">
                  <label className="format-label">
                    Preferred output format:
                  </label>
                  <select
                    value={preferredDownloadFormat}
                    onChange={(e) =>
                      setPreferredDownloadFormat(
                        e.target.value as "csv" | "excel",
                      )
                    }
                    className="format-dropdown"
                    disabled={isUploading}
                  >
                    <option value="csv">CSV</option>
                    <option value="excel">Excel</option>
                  </select>
                </div>

                <label
                  htmlFor="file-input"
                  className="upload-button"
                  style={{
                    cursor: isUploading ? "not-allowed" : "pointer",
                    opacity: isUploading ? 0.6 : 1,
                  }}
                >
                  {isUploading ? "Uploading..." : "Choose file"}
                </label>
              </div>

              {/* Select File Button */}
              <div className="button-row">
                <button
                  className="generate-btn select-document-btn"
                  onClick={handleMainButton}
                  disabled={isUploading}
                >
                  Select a Document to Analyse
                </button>
              </div>
            </div>
          ) : (
            <div className="analysis-section">
              <div className="selected-document-info">
                <div className="selected-document-card">
                  <div className="select-document-header">
                    <span className="selected-label">
                      Selected for Analysis
                    </span>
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
                        <span className="selected-filename">
                          {doc.filename}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="button-row">
                <button
                  className="generate-btn"
                  onClick={handleMainButton}
                  disabled={isUploading}
                >
                  Generate Ambiguity Analysis
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Question Section */}
        <div
          className={`question-section ${isChatExpanded ? "chat-expanded" : ""}`}
        >
          {isChatExpanded && (
            <div className="chat-interface">
              <div className="chat-header">
                <h3 className="chat-title">Sentence Analysis</h3>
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

              <div className="chat-body">
                {chatHistory.length === 0 ? (
                  <div className="empty-chat">
                    <p>Enter a phrase or clause from your contract...</p>
                    <p
                      style={{
                        fontSize: "0.875rem",
                        color: "#6b7280",
                        marginTop: "0.5rem",
                      }}
                    >
                      <strong>Demo:</strong> Try "reasonable notice" or
                      "satisfactory completion"
                    </p>
                  </div>
                ) : (
                  chatHistory.map((message, index) => (
                    <div key={index} className={`message-row ${message.type}`}>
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
              placeholder="Enter a phrase or clause from your contract..."
              className="question-input"
              value={sentence}
              onChange={(e) => setSentence(e.target.value)}
              onFocus={handleInputFocus}
              onKeyPress={(e) => {
                if (e.key === "Enter") {
                  handleAnalyseSentence();
                }
              }}
              disabled={isAnalysing || isUploading}
            />
            <button
              className="analyze-button"
              onClick={handleAnalyseSentence}
              disabled={isAnalysing || isUploading}
            >
              {isAnalysing ? (
                <svg
                  className="spinner"
                  viewBox="0 0 24 24"
                  width="20"
                  height="20"
                  role="img"
                  aria-label="Loading"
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
              style={{ color: "red", marginTop: "0.5rem", textAlign: "center" }}
            >
              Error: {error}
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
