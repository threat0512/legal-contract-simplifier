"use client";

import React, {
  createContext,
  useContext,
  useState,
  ReactNode,
  useCallback,
} from "react";

/* Analysis Result Types */
export interface AnalysisResult {
  row_number?: number;
  contract_name: string;
  sentence: string;
  analysis: string;
}

export interface SentenceAnalysisResponse {
  success: boolean;
  analysis: string;
}

/* Prompt Lab Context Type */
interface PromptLabContextType {
  /* Analysis State */
  isAnalysing: boolean;
  analysisResults: AnalysisResult[] | null;
  currentAnalysis: string | null;
  error: string | null;

  /* Analysis Methods */
  analyseFile: (file: File, agentId: string, modelId: string) => Promise<Blob>;
  analyseSentence: (
    sentence: string,
    contractName: string,
    agentId: string,
    modelId: string,
  ) => Promise<SentenceAnalysisResponse>;
  clearAnalysis: () => void;

  /* File Analysis State */
  isFileAnalysing: boolean;
  fileAnalysisError: string | null;
}

/* Context */
const PromptLabContext = createContext<PromptLabContextType | undefined>(
  undefined,
);

// Helper function to download CSV
export const downloadCSV = (
  blob: Blob,
  filename: string = "promptlab_analysis.csv",
) => {
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.style.display = "none";
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  window.URL.revokeObjectURL(url);
  document.body.removeChild(a);
};

/* Provider */
export function PromptLabProvider({ children }: { children: ReactNode }) {
  const [isAnalysing, setIsAnalysing] = useState(false);
  const [isFileAnalysing, setIsFileAnalysing] = useState(false);
  const [analysisResults, setAnalysisResults] = useState<
    AnalysisResult[] | null
  >(null);
  const [currentAnalysis, setCurrentAnalysis] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [fileAnalysisError, setFileAnalysisError] = useState<string | null>(
    null,
  );

  // Base URL for backend API
  const getBackendUrl = () => {
    const backendUrl = process.env.NEXT_PUBLIC_API_URL;

    if (!backendUrl) {
      console.error("NEXT_PUBLIC_API_URL environment variable is not set");
      throw new Error("Backend URL configuration missing");
    }

    return backendUrl;
  };
  /**
   * Analyse a file (multiple sentences)
   */
  const analyseFile = useCallback(
    async (file: File, agentId: string, modelId: string): Promise<Blob> => {
      setIsFileAnalysing(true);
      setFileAnalysisError(null);

      try {
        const formData = new FormData();
        formData.append("file", file);
        formData.append("agent_id", agentId);
        formData.append("model_id", modelId);

        console.log("Sending file analysis request to backend:", {
          filename: file.name,
          agentId,
          modelId,
          size: file.size,
        });

        const backendUrl = getBackendUrl();
        const response = await fetch(
          `${backendUrl}/api/promptlab/analyze-file`,
          {
            method: "POST",
            body: formData,
          },
        );

        if (!response.ok) {
          let errorMessage = "File analysis failed";

          try {
            const errorData = await response.json();
            errorMessage =
              errorData.message || `Server error: ${response.status}`;
          } catch (parseError) {
            errorMessage = `Server error: ${response.status} ${response.statusText}`;
          }

          throw new Error(errorMessage);
        }

        // Return the CSV blob for download
        const blob = await response.blob();

        // Validate that we got a CSV file
        if (blob.type !== "text/csv" && blob.size > 0) {
          console.warn("Unexpected file type received:", blob.type);
        }

        console.log("File analysis completed, CSV blob received:", {
          size: blob.size,
          type: blob.type,
        });

        return blob;
      } catch (err) {
        const errorMessage =
          err instanceof Error ? err.message : "File analysis failed";
        setFileAnalysisError(errorMessage);
        console.error("File analysis error:", err);
        throw err;
      } finally {
        setIsFileAnalysing(false);
      }
    },
    [],
  );

  /**
   * Analyse a single sentence
   */
  const analyseSentence = useCallback(
    async (
      sentence: string,
      contractName: string,
      agentId: string,
      modelId: string,
    ): Promise<SentenceAnalysisResponse> => {
      setIsAnalysing(true);
      setError(null);

      try {
        const payload = {
          sentence: sentence.trim(),
          contract_name: contractName || "",
          agent_id: agentId,
          model_id: modelId,
        };

        // Validate sentence
        if (!payload.sentence) {
          throw new Error("Sentence cannot be empty");
        }

        console.log("Sending sentence analysis request to backend:", payload);

        const backendUrl = getBackendUrl();
        const response = await fetch(
          `${backendUrl}/api/promptlab/evaluate-sentence`,
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
            },
            body: JSON.stringify(payload),
          },
        );

        if (!response.ok) {
          let errorMessage = "Sentence analysis failed";

          try {
            const errorData = await response.json();
            errorMessage =
              errorData.message || `Server error: ${response.status}`;
          } catch (parseError) {
            errorMessage = `Server error: ${response.status} ${response.statusText}`;
          }

          throw new Error(errorMessage);
        }

        const data: SentenceAnalysisResponse = await response.json();

        // Validate response structure
        if (!data.success || !data.analysis) {
          throw new Error("Invalid response format from backend");
        }

        setCurrentAnalysis(data.analysis);
        console.log("Sentence analysis result received from backend:", data);

        return data;
      } catch (err) {
        const errorMessage =
          err instanceof Error ? err.message : "Analysis failed";
        setError(errorMessage);
        console.error("Sentence analysis error:", err);
        throw err;
      } finally {
        setIsAnalysing(false);
      }
    },
    [],
  );

  /**
   * Clear analysis results
   */
  const clearAnalysis = useCallback(() => {
    setAnalysisResults(null);
    setCurrentAnalysis(null);
    setError(null);
    setFileAnalysisError(null);
  }, []);

  return (
    <PromptLabContext.Provider
      value={{
        isAnalysing,
        analysisResults,
        currentAnalysis,
        error,
        analyseFile,
        analyseSentence,
        clearAnalysis,
        isFileAnalysing,
        fileAnalysisError,
      }}
    >
      {children}
    </PromptLabContext.Provider>
  );
}

/**
 * Hook
 */
export function usePromptLab() {
  const context = useContext(PromptLabContext);

  if (context === undefined) {
    throw new Error("usePromptLab must be used within a PromptLabProvider");
  }

  return context;
}
