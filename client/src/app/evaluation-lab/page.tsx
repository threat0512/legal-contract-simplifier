"use client";
import AppLayout from "../components/AppLayout";
import EvaluationUploadBox from "../components/UploadBox";

export default function EvaluationPage() {
  return (
    <AppLayout showHeader={false}>
      <EvaluationUploadBox />
    </AppLayout>
  );
}
