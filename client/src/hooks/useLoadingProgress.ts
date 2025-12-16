import { useState, useCallback } from "react";

export interface LoadingStage {
  stage: string;
  progress: number;
}

export interface UseLoadingProgressReturn {
  isLoading: boolean;
  stage: string;
  progress: number;
  startLoading: (initialStage?: string, initialProgress?: number) => void;
  updateProgress: (stage: string, progress: number) => void;
  completeLoading: () => void;
  resetLoading: () => void;
}

export function useLoadingProgress(): UseLoadingProgressReturn {
  const [isLoading, setIsLoading] = useState(false);
  const [stage, setStage] = useState("");
  const [progress, setProgress] = useState(0);

  const startLoading = useCallback(
    (initialStage = "Starting...", initialProgress = 0) => {
      setIsLoading(true);
      setStage(initialStage);
      setProgress(initialProgress);
    },
    [],
  );

  const updateProgress = useCallback(
    (newStage: string, newProgress: number) => {
      setStage(newStage);
      setProgress(newProgress);
    },
    [],
  );

  const completeLoading = useCallback(async () => {
    setProgress(100);
    setStage("Complete!");

    // Small delay to show completion
    await new Promise((resolve) => setTimeout(resolve, 500));

    setIsLoading(false);
    setStage("");
    setProgress(0);
  }, []);

  const resetLoading = useCallback(() => {
    setIsLoading(false);
    setStage("");
    setProgress(0);
  }, []);

  return {
    isLoading,
    stage,
    progress,
    startLoading,
    updateProgress,
    completeLoading,
    resetLoading,
  };
}

// Predefined stage configurations for different operations
export const LOADING_STAGES = {
  // Prompt Lab Analysis Stages
  PROMPTLAB_ANALYSIS: [
    { stage: "Preparing document...", progress: 10 },
    { stage: "Initializing AI model...", progress: 30 },
    { stage: "Analyzing sentences for ambiguity...", progress: 50 },
    { stage: "Processing results...", progress: 75 },
    { stage: "Finalizing analysis...", progress: 90 },
  ],

  // Quick Upload Stages
  QUICK_UPLOAD: [
    { stage: "Preparing document...", progress: 20 },
    { stage: "Analyzing sentences for ambiguity...", progress: 50 },
    { stage: "Processing results...", progress: 75 },
  ],

  // File Upload Stages
  FILE_UPLOAD: [
    { stage: "Preparing upload...", progress: 10 },
    { stage: "Uploading file...", progress: 40 },
    { stage: "Processing document...", progress: 70 },
    { stage: "Finalizing...", progress: 90 },
  ],

  // Evaluation Lab Stages
  EVALUATION: [
    { stage: "Loading evaluation models...", progress: 15 },
    { stage: "Analyzing classifications...", progress: 40 },
    { stage: "Evaluating criteria...", progress: 65 },
    { stage: "Generating results...", progress: 85 },
  ],

  // PDF Extraction Stages
  PDF_EXTRACTION: [
    { stage: "Reading PDF...", progress: 20 },
    { stage: "Extracting text...", progress: 50 },
    { stage: "Processing sentences...", progress: 80 },
  ],
};

// Helper function to run through stages automatically
export async function runThroughStages(
  stages: LoadingStage[],
  updateProgress: (stage: string, progress: number) => void,
  minDelayMs = 300,
): Promise<void> {
  for (const { stage, progress } of stages) {
    updateProgress(stage, progress);
    await new Promise((resolve) => setTimeout(resolve, minDelayMs));
  }
}
