"use client";
import { useState } from "react";
import { Search, Send } from "lucide-react";

interface SearchBarProps {
  onSearch: (q: string) => void;
  isLoading?: boolean;
}

export default function SearchBar({ onSearch, isLoading }: SearchBarProps) {
  const [value, setValue] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!value.trim() || isLoading) return;
    onSearch(value.trim());
  };

  return (
    <form className="search-bar-outer" onSubmit={handleSubmit}>
      <Search className="search-icon" size={18} />
      <input
        className="search-input"
        type="text"
        placeholder="Search documents..."
        value={value}
        onChange={(e) => setValue(e.target.value)}
        disabled={isLoading}
      />
      <button type="submit" className="search-send-btn" disabled={isLoading}>
        {isLoading ? (
          <svg className="spinner" viewBox="0 0 24 24" width="16" height="16">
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
          <Send size={16} />
        )}
      </button>
    </form>
  );
}
