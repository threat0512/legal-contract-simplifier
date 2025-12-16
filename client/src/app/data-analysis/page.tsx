"use client";

import AppLayout from "../components/AppLayout";
import DataAnalysisDashboard from "./DataAnalysisDashboard";
import "./data-analysis.css";

export default function DataAnalysisPage() {
  return (
    <AppLayout showHeader={false}>
      <div className="data-analysis-container">
        <DataAnalysisDashboard />
      </div>
    </AppLayout>
  );
}
