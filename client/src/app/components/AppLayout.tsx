"use client";

import { useState, ReactNode } from "react";
import Sidebar from "./Sidebar";
import Header from "./Header";
import "../globals.css";

interface AppLayoutProps {
  children:
    | ReactNode
    | ((props: {
        isSidebarCollapsed: boolean;
        selectedAgentId: string;
        selectedModelId: string;
        onAgentChange: (agentId: string) => void;
        onModelChange: (modelId: string) => void;
      }) => ReactNode);
  showHeader?: boolean;
}

export default function AppLayout({
  children,
  showHeader = true,
}: AppLayoutProps) {
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [selectedAgentId, setSelectedAgentId] = useState("agent_plain");
  const [selectedModelId, setSelectedModelId] = useState("llama3.2:latest");

  const renderChildren = () => {
    if (typeof children === "function") {
      return children({
        isSidebarCollapsed: isCollapsed,
        selectedAgentId,
        selectedModelId,
        onAgentChange: setSelectedAgentId,
        onModelChange: setSelectedModelId,
      });
    }
    return children;
  };

  return (
    <div
      className="app-container"
      style={{ display: "flex", minHeight: "100vh" }}
    >
      {/* Sidebar */}
      <Sidebar isCollapsed={isCollapsed} setIsCollapsed={setIsCollapsed} />

      {/* Main Content */}
      <div className="main-content" style={{ flex: 1 }}>
        {showHeader && (
          <Header
            isSidebarCollapsed={isCollapsed}
            onAgentChange={setSelectedAgentId}
            onModelChange={setSelectedModelId}
          />
        )}

        <div style={{ padding: "2rem" }}>{renderChildren()}</div>
      </div>
    </div>
  );
}
