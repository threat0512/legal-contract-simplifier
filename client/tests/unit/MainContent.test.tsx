import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import MainContent from "../../src/app/components/MainContent";

// Mock the UploadContext
jest.mock("../../src/app/contexts/UploadContext", () => ({
  useUpload: () => ({
    uploadedDocuments: [],
    selectedDocuments: [],
    isLoading: false,
    uploadStatus: "idle",
    uploadErrorMessage: "",
    uploadFile: jest.fn(),
    refreshDocuments: jest.fn(),
    selectDocument: jest.fn(),
    deselectDocument: jest.fn(),
    deleteDocument: jest.fn(),
    deleteDocuments: jest.fn(),
    deleteMultipleDocuments: jest.fn(),
    clearAllDocuments: jest.fn(),
    downloadCSV: jest.fn(),
    downloadExcel: jest.fn(),
    preferredDownloadFormat: "csv",
    setPreferredDownloadFormat: jest.fn(),
    customCriteria: [],
    setCustomCriteria: jest.fn(),
    uploadedFileObject: null,
    setUploadedFileObject: jest.fn(),
    clearSelection: jest.fn(),
    isDocumentSelected: jest.fn(() => false),
  }),
}));

// Mock the PromptLabContext
jest.mock("../../src/app/contexts/PromptLabContext", () => ({
  usePromptLab: () => ({
    prompts: [],
    selectedPrompt: null,
    isLoading: false,
    error: null,
    createPrompt: jest.fn(),
    updatePrompt: jest.fn(),
    deletePrompt: jest.fn(),
    selectPrompt: jest.fn(),
    clearSelectedPrompt: jest.fn(),
    refreshPrompts: jest.fn(),
  }),
}));

// Mock Next.js router
jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: jest.fn(),
    replace: jest.fn(),
    back: jest.fn(),
    forward: jest.fn(),
    refresh: jest.fn(),
    prefetch: jest.fn(),
  }),
}));

describe("MainContent Component", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("renders without crashing", () => {
    render(<MainContent />);
    // Test that the component renders without throwing an error
    expect(document.body).toBeInTheDocument();
  });

  it("renders main content structure", () => {
    render(<MainContent />);
    // Look for common elements that should be in MainContent
    const mainContainer =
      document.querySelector(".main-content") ||
      document.querySelector('[role="main"]') ||
      document.querySelector("main");
    expect(mainContainer).toBeInTheDocument();
  });

  it("displays content when rendered", () => {
    render(<MainContent />);
    // Test that some content is rendered
    expect(document.body.firstChild).not.toBeEmptyDOMElement();
  });

  it("has proper component structure", () => {
    const { container } = render(<MainContent />);
    // Test that the component has some HTML structure
    expect(container.firstChild).toBeTruthy();
  });
});
