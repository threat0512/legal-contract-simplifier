"use client";
import { useState } from "react";
import SearchBar from "./SearchBar";
import SearchResults from "./SearchResults";
import "./search.css";

export default function SearchContent({
  isSidebarCollapsed,
}: {
  isSidebarCollapsed: boolean;
}) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchDoc[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [loadingStage, setLoadingStage] = useState("");
  const [progressPercentage, setProgressPercentage] = useState(0);

  const BASE_URL =
    process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ||
    "http://localhost:5001";

  const loadAllFiles = async () => {
    setIsLoading(true);
    setProgressPercentage(0);

    try {
      setLoadingStage("Initializing...");
      setProgressPercentage(10);
      await new Promise((resolve) => setTimeout(resolve, 300));

      setLoadingStage("Fetching all documents...");
      setProgressPercentage(30);

      const res = await fetch(`${BASE_URL}/api/search/csvs`);
      if (!res.ok) throw new Error("Failed to load files");

      setLoadingStage("Processing files...");
      setProgressPercentage(60);

      const data = await res.json();

      setLoadingStage("Organizing results...");
      setProgressPercentage(80);

      const seen = new Set<string>();
      const files = data.files
        .filter((f: any) => {
          const name = f.display_name || f.object_name;
          if (seen.has(name)) return false;
          seen.add(name);
          return true;
        })
        .map((f: any) => ({
          object_name: f.object_name,
          document_name:
            f.display_name || f.object_name.split("/").pop() || "Untitled",
          csv_download_url: null,
          excel_download_url: null,
        }));

      setProgressPercentage(100);
      setLoadingStage("Complete!");
      await new Promise((resolve) => setTimeout(resolve, 500));

      setQuery("all");
      setResults(files);
    } catch (err) {
      console.error(err);
      alert("Failed to load all files");
    } finally {
      setIsLoading(false);
      setLoadingStage("");
      setProgressPercentage(0);
    }
  };

  const handleSearch = async (q: string) => {
    setQuery(q);
    setIsLoading(true);
    setProgressPercentage(0);

    try {
      setLoadingStage("Starting search...");
      setProgressPercentage(0);
      await new Promise((resolve) => setTimeout(resolve, 300));

      setLoadingStage("Searching documents...");
      setProgressPercentage(25);

      const res = await fetch(`${BASE_URL}/api/search/search`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ query: q }),
      });

      if (!res.ok) throw new Error("Search failed");

      setLoadingStage("Analyzing matches...");
      setProgressPercentage(50);

      const data = await res.json();

      setLoadingStage("Processing results...");
      setProgressPercentage(75);

      const searchResults = data.results.map((item: any) => ({
        object_name: item.csv_object_name,
        document_name: item.document_name,
        csv_download_url: item.csv_download_url,
        excel_download_url: item.excel_download_url,
        sentence: item.sentence,
        page: item.page,
        line_order: item.line_order,
        match_count: item.match_count,
      }));

      setProgressPercentage(100);
      setLoadingStage("Complete!");
      await new Promise((resolve) => setTimeout(resolve, 500));

      setResults(searchResults);
    } catch (err) {
      console.error(err);
      setResults([]);
    } finally {
      setIsLoading(false);
      setLoadingStage("");
      setProgressPercentage(0);
    }
  };

  return (
    <>
      {/* Loading Progress Overlay */}
      {isLoading && (
        <div className="loading-overlay">
          <div className="loading-modal">
            <div className="loading-content">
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

              <div className="loading-title">Processing Search</div>
              <div className="loading-stage">{loadingStage}</div>

              <div className="progress-bar-container">
                <div
                  className="progress-bar-fill"
                  style={{ width: `${progressPercentage}%` }}
                />
              </div>
              <div className="progress-percentage">{progressPercentage}%</div>

              <p className="loading-message">
                This may take a few moments depending on the number of
                documents.
              </p>
            </div>
          </div>
        </div>
      )}

      <div
        className="search-hero"
        style={{
          paddingLeft: isSidebarCollapsed ? "3rem" : "13rem",
        }}
      >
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

        <div className="search-fade-container">
          <div className="search-page">
            <div className="search-header">
              <div className="search-title-block">
                <h2 className="hero-title">Global Search</h2>
                <p className="hero-description">
                  Search across all processed documents and download csv files
                  of the previously extracted sentences.
                </p>
                <button
                  className="search-view-files-btn"
                  onClick={loadAllFiles}
                  disabled={isLoading}
                >
                  View All
                </button>
              </div>
            </div>
            <SearchBar onSearch={handleSearch} isLoading={isLoading} />
            <SearchResults results={results} />
          </div>
        </div>
      </div>
    </>
  );
}

interface SearchDoc {
  object_name: string;
  document_name: string;
  csv_download_url: string | null;
  excel_download_url: string | null;
  sentence?: string;
  page?: number;
  line_order?: number;
  match_count?: number;
}
