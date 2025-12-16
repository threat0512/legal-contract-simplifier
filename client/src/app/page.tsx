"use client";
import AppLayout from "./components/AppLayout";
import MainContent from "./components/MainContent";

export default function Home() {
  return (
    <AppLayout>
      {({ selectedAgentId, selectedModelId }) => (
        <MainContent
          selectedAgentId={selectedAgentId}
          selectedModelId={selectedModelId}
        />
      )}
    </AppLayout>
  );
}
