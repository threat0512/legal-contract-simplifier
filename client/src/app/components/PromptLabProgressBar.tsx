"use client";

import React from "react";
import "./promptLabProgress.css";

export interface PromptLabProgressProps {
  isActive: boolean;
  stage: string;
  progress: number;
  processedRows?: number;
  totalRows?: number;
  modelName?: string;
}

export default function PromptLabProgressBar({
  isActive,
  stage,
  progress,
  processedRows,
  totalRows,
  modelName,
}: PromptLabProgressProps) {
  if (!isActive) return null;

  return (
    <div className="prompt-progress-bar fade-in-up">
      <div className="prompt-progress-content">
        {/* Model Info Badge */}
        {modelName && (
          <div className="prompt-model-badge">
            <span className="prompt-model-icon">⚡</span>
            <span className="prompt-model-name">{modelName}</span>
          </div>
        )}

        {/* Stage & Row Counter */}
        <div className="prompt-stage-wrapper">
          <div className="prompt-spinner">
            <svg className="prompt-spinner-icon" viewBox="0 0 24 24">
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

          <div className="prompt-text-group">
            <span className="prompt-stage-text">{stage}</span>
            {totalRows && processedRows !== undefined && (
              <span className="prompt-row-counter">
                Processing row {processedRows} of {totalRows}
              </span>
            )}
          </div>
        </div>

        {/* Progress Bar Track */}
        <div className="prompt-progress-track">
          <div
            className="prompt-progress-fill"
            style={{ width: `${Math.min(progress, 100)}%` }}
          />
        </div>

        {/* Percentage */}
        <div className="prompt-progress-percentage">
          {Math.min(progress, 100)}%
        </div>
      </div>
    </div>
  );
}
