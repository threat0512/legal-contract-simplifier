"use client";

import { Dispatch, SetStateAction } from "react";

interface HeaderProps {
  isSidebarCollapsed?: boolean;
  onAgentChange?: Dispatch<SetStateAction<string>>;
  onModelChange?: Dispatch<SetStateAction<string>>;
}

export default function Header({
  isSidebarCollapsed = false,
  onAgentChange,
  onModelChange,
}: HeaderProps) {
  return (
    <header
      className={`header ${isSidebarCollapsed ? "sidebar-collapsed" : ""}`}
    ></header>
  );
}
