"use client";

import React from "react";
import "./evaluationProgress.css";

export interface EvaluationProgressProps {
  isActive: boolean;
  stage: string;
  progress: number;
  currentModel: string;
  modelProgress: { current: number; total: number };
}

export default function EvaluationProgressBar({
  isActive,
  stage,
  progress,
  currentModel,
  modelProgress,
}: EvaluationProgressProps) {
  if (!isActive) return null;

  return (
    <div className="eval-progress-bar">
      <div className="eval-progress-content">
        {/* Model Info Badge */}
        {currentModel && (
          <div className="eval-model-badge">
            <span className="eval-model-icon">⚡</span>
            <span className="eval-model-name">{currentModel}</span>
          </div>
        )}

        {/* Stage & Model Counter */}
        <div className="eval-stage-wrapper">
          <div className="eval-spinner">
            <svg className="eval-spinner-icon" viewBox="0 0 24 24">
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
          </div>

          <div className="eval-text-group">
            <span className="eval-stage-text">{stage}</span>
            {modelProgress.total > 0 && (
              <span className="eval-row-counter">
                Evaluating with model {modelProgress.current} of{" "}
                {modelProgress.total}
              </span>
            )}
          </div>
        </div>

        {/* Progress Bar Track */}
        <div className="eval-progress-track">
          <div
            className="eval-progress-fill"
            style={{ width: `${Math.min(progress, 100)}%` }}
          />
        </div>

        {/* Percentage */}
        <div className="eval-progress-percentage">
          {Math.min(progress, 100)}%
        </div>
      </div>
    </div>
  );
}
