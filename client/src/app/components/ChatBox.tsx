"use client";

import { useState } from "react";
import { useUpload } from "../contexts/UploadContext";
import "./ChatBox.css";

export default function ChatBox({ isDisabled }: { isDisabled: boolean }) {
  const { customCriteria, setCustomCriteria } = useUpload();
  const [input, setInput] = useState("");

  const addCriterion = () => {
    const trimmed = input.trim();
    if (!trimmed) return;
    if (customCriteria.includes(trimmed)) return; // prevent duplicates
    setCustomCriteria([...customCriteria, trimmed]);
    setInput("");
  };

  const handleKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      e.preventDefault();
      addCriterion();
    }
  };

  const removeCriterion = (criterion: string) => {
    setCustomCriteria(customCriteria.filter((c) => c !== criterion));
  };

  return (
    <div className="criteria-inline">
      <label className="criteria-label">Custom Evaluation Criteria</label>

      {/* Input */}
      <div className="criteria-input-row">
        <input
          type="text"
          value={input}
          placeholder="Enter one criteria at a time (e.g. Spelling)"
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyPress}
          className="criteria-input"
          disabled={isDisabled}
        />

        <button
          onClick={addCriterion}
          className="criteria-add-btn"
          disabled={isDisabled}
        >
          +
        </button>
      </div>

      {/* Tags */}
      <div className="criteria-tag-container">
        {customCriteria.map((criterion, i) => (
          <div className="criteria-tag" key={i}>
            {criterion}
            <button
              className="criteria-tag-remove"
              onClick={() => removeCriterion(criterion)}
            >
              ×
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
