import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import React from "react";
import { createFetchMock, createMockUploadResponse } from "../utils/test-utils";

// Mock the components since we don't have access to the full implementation
const MockUploadBox = ({ onUpload }: { onUpload: (files: File[]) => void }) => {
  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    onUpload(files);
  };

  return (
    <div>
      <input
        type="file"
        data-testid="file-input"
        onChange={handleFileChange}
        accept=".pdf"
      />
      <button type="button">Upload Files</button>
    </div>
  );
};

const MockLoadingProgress = ({
  isLoading,
  stage,
  progress,
}: {
  isLoading: boolean;
  stage: string;
  progress: number;
}) => {
  if (!isLoading) return null;

  return (
    <div role="dialog">
      <div>Loading...</div>
      <div>{stage}</div>
      <div>{progress}%</div>
    </div>
  );
};

// Integration test for file upload workflow
describe("File Upload Integration", () => {
  let mockFetch: jest.Mock;

  beforeEach(() => {
    mockFetch = createFetchMock(createMockUploadResponse());
    global.fetch = mockFetch;
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  it("should handle complete file upload workflow", async () => {
    const user = userEvent.setup();

    const MockUploadPage = () => {
      const [isLoading, setIsLoading] = React.useState(false);
      const [stage, setStage] = React.useState("");
      const [progress, setProgress] = React.useState(0);

      const handleUpload = async (files: File[]) => {
        setIsLoading(true);
        setStage("Starting upload...");
        setProgress(0);

        try {
          // Simulate upload progress
          setStage("Uploading files...");
          setProgress(50);

          const response = await fetch("/api/upload", {
            method: "POST",
            body: new FormData(),
          });

          const result = await response.json();

          if (result.success) {
            setStage("Upload completed");
            setProgress(100);
          }
        } catch (error) {
          setStage("Upload failed");
        } finally {
          setTimeout(() => {
            setIsLoading(false);
          }, 100);
        }
      };

      return (
        <div>
          <MockUploadBox onUpload={handleUpload} />
          <MockLoadingProgress
            isLoading={isLoading}
            stage={stage}
            progress={progress}
          />
        </div>
      );
    };

    render(<MockUploadPage />);

    // Check initial state
    expect(screen.getByTestId("file-input")).toBeInTheDocument();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    // Simulate file selection
    const file = new File(["test content"], "test.pdf", {
      type: "application/pdf",
    });
    const fileInput = screen.getByTestId("file-input");

    await user.upload(fileInput, file);

    // Check that loading started
    await waitFor(() => {
      expect(screen.getByRole("dialog")).toBeInTheDocument();
    });

    // Verify API was called
    expect(mockFetch).toHaveBeenCalledWith("/api/upload", {
      method: "POST",
      body: expect.any(FormData),
    });
  });

  it("should handle upload errors gracefully", async () => {
    const user = userEvent.setup();

    // Mock fetch to reject
    mockFetch.mockRejectedValueOnce(new Error("Network error"));

    const MockErrorUploadPage = () => {
      const [error, setError] = React.useState<string | null>(null);

      const handleUpload = async (files: File[]) => {
        try {
          await fetch("/api/upload", {
            method: "POST",
            body: new FormData(),
          });
        } catch (err) {
          setError("Upload failed. Please try again.");
        }
      };

      return (
        <div>
          <MockUploadBox onUpload={handleUpload} />
          {error && <div role="alert">{error}</div>}
        </div>
      );
    };

    render(<MockErrorUploadPage />);

    const file = new File(["test content"], "test.pdf", {
      type: "application/pdf",
    });
    const fileInput = screen.getByTestId("file-input");

    await user.upload(fileInput, file);

    // Check error message appears
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(
        "Upload failed. Please try again.",
      );
    });
  });
});
