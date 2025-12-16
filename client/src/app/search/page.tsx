"use client";

import AppLayout from "../components/AppLayout";
import SearchContent from "./SearchContent";

export default function SearchPage() {
  return (
    <AppLayout showHeader={false}>
      {({ isSidebarCollapsed }) => (
        <SearchContent isSidebarCollapsed={isSidebarCollapsed} />
      )}
    </AppLayout>
  );
}
