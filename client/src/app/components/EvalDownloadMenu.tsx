"use client";
import { useState, useRef, useEffect } from "react";
import { Download } from "lucide-react";

export default function EvalDownloadMenu() {
  const [open, setOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement | null>(null);

  const toggleDropdown = () => setOpen((prev) => !prev);
  const handleDownload = async (format: "csv" | "txt" | "xlsx") => {
    try {
      const BASE_URL =
        process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ||
        "http://localhost:5001";

      // default CSV
      const endpoint =
        format === "csv"
          ? `${BASE_URL}/api/evaluation/download`
          : `${BASE_URL}/api/evaluation/download?format=${format}`;

      const res = await fetch(endpoint);

      if (!res.ok) {
        throw new Error("Failed to download file");
      }

      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");

      link.href = url;
      link.download = `evaluation.${format}`;
      link.click();

      URL.revokeObjectURL(url);
    } catch (err) {
      console.error(err);
      alert("Download failed");
    }

    setOpen(false);
  };

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  return (
    <div className="eval-download-menu" ref={menuRef}>
      <button className="eval-download-icon-btn" onClick={toggleDropdown}>
        <Download size={18} />
      </button>

      <div
        className={`eval-download-dropdown-wrapper ${open ? "visible" : ""}`}
      >
        <div className="eval-download-dropdown">
          <button onClick={() => handleDownload("csv")}>.csv</button>
          <button onClick={() => handleDownload("txt")}>.txt</button>
          <button onClick={() => handleDownload("xlsx")}>.xlsx</button>
        </div>
      </div>
    </div>
  );
}
