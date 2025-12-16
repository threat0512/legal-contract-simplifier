"use client";

import React from "react";

export interface LoadingProgressProps {
  isLoading: boolean;
  stage: string;
  progress: number;
  title?: string;
  message?: string;
  onCancel?: () => void;
}

export default function LoadingProgress({
  isLoading,
  stage,
  progress,
  title = "Processing...",
  message = "Please wait while we process your request.",
  onCancel,
}: LoadingProgressProps) {
  if (!isLoading) return null;

  return (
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

          {/* Title */}
          {title && <div className="loading-title">{title}</div>}

          {/* Loading Stage */}
          {stage && <div className="loading-stage">{stage}</div>}

          {/* Progress Bar */}
          <div className="progress-bar-container">
            <div
              className="progress-bar-fill"
              style={{ width: `${Math.min(progress, 100)}%` }}
            />
          </div>
          <div className="progress-percentage">{Math.min(progress, 100)}%</div>

          {/* Message */}
          {message && <p className="loading-message">{message}</p>}

          {/* Optional Cancel Button */}
          {onCancel && (
            <button className="loading-cancel-btn" onClick={onCancel}>
              Cancel
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
