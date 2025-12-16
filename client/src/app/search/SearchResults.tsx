"use client";
import { Download, FileText } from "lucide-react";

interface SearchResult {
  document_name: string;
  object_name: string;
  csv_download_url: string | null;
  excel_download_url: string | null;
  sentence?: string;
  page?: number;
  line_order?: number;
  match_count?: number;
}

interface Props {
  results: SearchResult[];
}

export default function SearchResults({ results }: Props) {
  const BASE_URL =
    process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ||
    "http://localhost:5001";

  const handleDownload = async (result: SearchResult) => {
    try {
      if (result.csv_download_url) {
        const link = document.createElement("a");
        link.href = result.csv_download_url;
        link.download = result.document_name.replace(".pdf", "_sentences.csv");
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
      } else {
        const objectNameWithoutPrefix = result.object_name.replace("csv/", "");
        const endpoint = `${BASE_URL}/api/upload/download-csv/${objectNameWithoutPrefix}`;
        const res = await fetch(endpoint);
        if (!res.ok) throw new Error("Failed to download file");
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = result.document_name.replace(".pdf", "_sentences.csv");
        link.click();
        URL.revokeObjectURL(url);
      }
    } catch (err) {
      console.error(err);
      alert("Download failed. Please try again.");
    }
  };

  const truncateSentence = (sentence: string, maxLength: number = 150) => {
    if (sentence.length <= maxLength) return sentence;
    return sentence.substring(0, maxLength) + "...";
  };

  if (!results || results.length === 0) {
    return (
      <div style={{ marginTop: "2rem", textAlign: "center" }}>
        <FileText size={48} style={{ color: "#ccc", marginBottom: "1rem" }} />
        <p style={{ color: "#777", fontSize: "1.1rem" }}>
          No results found. Try searching for contract terms or clauses.
        </p>
      </div>
    );
  }

  return (
    <div className="search-results">
      {results.map((r, i) => (
        <div key={i} className="search-result-item">
          <div className="search-result-content">
            <div className="search-result-header">
              <div className="search-result-info">
                <p className="search-result-name">{r.document_name}</p>
              </div>
            </div>

            {r.sentence && (
              <div className="search-sentence-preview">
                <div className="search-sentence-label">
                  {r.page && `On page ${r.page}:`}
                </div>
                <p className="search-sentence-text">
                  "{truncateSentence(r.sentence)}"
                </p>
              </div>
            )}
          </div>

          <button
            className="search-download-btn"
            onClick={() => handleDownload(r)}
            aria-label="Download CSV"
            title="Download extracted sentences"
          >
            <Download className="download-icon" />
          </button>
        </div>
      ))}
    </div>
  );
}
