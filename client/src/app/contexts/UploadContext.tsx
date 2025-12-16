"use client";

import React, {
  createContext,
  useContext,
  useState,
  ReactNode,
  useCallback,
} from "react";

/* Uploaded Document Structure */
export interface UploadedDocument {
  id: string;
  filename: string;
  uploadDate: string;
  status: "Processing" | "Complete" | "Error";
  size: string;
  progress?: number;
  csv_file_id?: string;
  excel_file_id?: string;
}

/* Upload Context Type */
interface UploadContextType {
  /* Document Management type */
  uploadedDocuments: UploadedDocument[];
  deleteDocument: (id: string) => Promise<void>;
  deleteMultipleDocuments: (ids: string[]) => Promise<void>;
  clearAllDocuments: () => Promise<void>;
  refreshDocuments: () => Promise<void>;
  isLoading: boolean;
  customCriteria: string[];
  setCustomCriteria: (criteria: string[]) => void;

  /* Upload Functionality */
  uploadFile: (file: File) => Promise<void>;
  uploadStatus:
    | "idle"
    | "getting_url"
    | "uploading"
    | "confirming"
    | "success"
    | "error";
  uploadErrorMessage: string | null;

  /* Download Functionality */
  downloadCSV: (objectName: string, filename?: string) => Promise<void>;
  downloadExcel: (objectName: string, filename?: string) => Promise<void>;
  preferredDownloadFormat: "csv" | "excel";
  setPreferredDownloadFormat: (format: "csv" | "excel") => void;

  /* Document selection */
  selectedDocuments: UploadedDocument[];
  selectDocument: (document: UploadedDocument) => void;
  deselectDocument: (documentId: string) => void;
  clearSelection: () => void;
  isDocumentSelected: (documentId: string) => boolean;
  uploadedFileObject: File | null;
  setUploadedFileObject: (file: File | null) => void;
}

/* Set context to undefined as default */
const UploadContext = createContext<UploadContextType | undefined>(undefined);

/* Upload Provider Wrapper and State Manager */
export function UploadProvider({ children }: { children: ReactNode }) {
  const [uploadedDocuments, setUploadedDocuments] = useState<
    UploadedDocument[]
  >([]);
  const [isLoading, setIsLoading] = useState(false);
  const [selectedDocuments, setSelectedDocuments] = useState<
    UploadedDocument[]
  >([]);
  const [uploadStatus, setUploadStatus] = useState<
    "idle" | "getting_url" | "uploading" | "confirming" | "success" | "error"
  >("idle");
  const [uploadErrorMessage, setUploadErrorMessage] = useState<string | null>(
    null,
  );
  const [uploadedFileObject, setUploadedFileObject] = useState<File | null>(
    null,
  );
  const [preferredDownloadFormat, setPreferredDownloadFormat] = useState<
    "csv" | "excel"
  >("csv");
  const [customCriteria, setCustomCriteria] = useState<string[]>([]);

  /** Selection Helpers */
  const selectDocument = useCallback((document: UploadedDocument) => {
    setSelectedDocuments((prev) => {
      const isAlreadySelected = prev.some((doc) => doc.id === document.id);
      return isAlreadySelected
        ? prev.filter((doc) => doc.id !== document.id)
        : [...prev, document];
    });
  }, []);

  const deselectDocument = useCallback((documentId: string) => {
    setSelectedDocuments((prev) => prev.filter((doc) => doc.id !== documentId));
  }, []);

  const clearSelection = useCallback(() => {
    setSelectedDocuments([]);
  }, []);

  const isDocumentSelected = useCallback(
    (documentId: string) => {
      return selectedDocuments.some((doc) => doc.id === documentId);
    },
    [selectedDocuments],
  );

  /** Fetch Documents */
  const refreshDocuments = useCallback(async () => {
    setIsLoading(true);
    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL}/api/upload/getdocuments`,
      );
      if (response.ok) {
        const data = await response.json();
        if (data.success) {
          setUploadedDocuments(data.documents);
        }
      }
    } catch (error) {
      console.error("Failed to fetch documents:", error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  /** Delete Single Document */
  const deleteDocument = async (id: string) => {
    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL}/api/delete/pdf/${id}`,
        {
          method: "DELETE",
        },
      );

      if (response.ok) {
        setUploadedDocuments((prev) => prev.filter((doc) => doc.id !== id));
        deselectDocument(id);
      } else {
        console.error("Failed to delete document from backend");
      }
    } catch (error) {
      console.error("Error deleting document:", error);
    }
  };

  /** Delete Multiple Documents */
  const deleteMultipleDocuments = async (ids: string[]) => {
    if (ids.length === 0) return;

    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL}/api/delete/pdfs`,
        {
          method: "DELETE",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ids }),
        },
      );
      if (response.ok) {
        setUploadedDocuments((prev) =>
          prev.filter((doc) => !ids.includes(doc.id)),
        );
        setSelectedDocuments((prev) =>
          prev.filter((doc) => !ids.includes(doc.id)),
        );
      }
    } catch (error) {
      console.error("Error deleting documents:", error);
    }
  };

  /** Clear All Documents */
  const clearAllDocuments = async () => {
    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL}/api/delete/reset`,
        {
          method: "DELETE",
        },
      );
      if (response.ok) {
        setUploadedDocuments([]);
        clearSelection();
      }
    } catch (error) {
      console.error("Error clearing all documents:", error);
    }
  };

  /** Download CSV */
  const downloadCSV = useCallback(
    async (objectName: string, filename?: string) => {
      try {
        const cleanObjectName = objectName.replace(/^csv\//, "");
        const downloadResponse = await fetch(
          `${process.env.NEXT_PUBLIC_API_URL}/api/upload/download-csv/${cleanObjectName}`,
          { method: "GET", headers: { Accept: "text/csv" } },
        );

        if (!downloadResponse.ok)
          throw new Error("Failed to download CSV file");

        const blob = await downloadResponse.blob();
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download =
          filename || cleanObjectName.split("/").pop() || "download.csv";
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.URL.revokeObjectURL(url);
      } catch (error) {
        console.error("Error downloading CSV:", error);
        throw error;
      }
    },
    [],
  );

  /** Download Excel */
  const downloadExcel = useCallback(
    async (objectName: string, filename?: string) => {
      try {
        const cleanObjectName = objectName.replace(/^xlsx\//, "");
        const downloadResponse = await fetch(
          `${process.env.NEXT_PUBLIC_API_URL}/api/upload/download-xlsx/${cleanObjectName}`,
          {
            method: "GET",
            headers: {
              Accept:
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            },
          },
        );

        if (!downloadResponse.ok)
          throw new Error("Failed to download Excel file");

        const blob = await downloadResponse.blob();
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download =
          filename || cleanObjectName.split("/").pop() || "download.xlsx";
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.URL.revokeObjectURL(url);
      } catch (error) {
        console.error("Error downloading Excel:", error);
        throw error;
      }
    },
    [],
  );

  /** Main Upload */
  const uploadFile = useCallback(
    async (file: File) => {
      if (!file) return;

      try {
        const validTypes = [".pdf", ".zip", ".csv", ".xlsx"];
        const extension = "." + file.name.split(".").pop()?.toLowerCase();
        if (!validTypes.includes(extension))
          throw new Error("Please select a PDF or ZIP file");

        setUploadStatus("getting_url");
        setUploadErrorMessage(null);

        const urlResponse = await fetch(
          `${process.env.NEXT_PUBLIC_API_URL}/api/upload/generate-url`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              filename: file.name,
              content_type: file.type || "application/octet-stream",
            }),
          },
        );

        if (!urlResponse.ok) throw new Error("Failed to generate upload URL");

        const urlData = await urlResponse.json();
        const { object_name, presigned_url } = urlData.data;

        // Upload to MinIO
        setUploadStatus("uploading");
        await new Promise<void>((resolve, reject) => {
          const xhr = new XMLHttpRequest();
          xhr.onload = () =>
            xhr.status === 200 ? resolve() : reject(new Error("Upload failed"));
          xhr.onerror = () => reject(new Error("Upload failed"));
          xhr.open("PUT", presigned_url);
          xhr.setRequestHeader("Content-Type", file.type);
          xhr.send(file);
        });

        // Confirm upload
        setUploadStatus("confirming");
        const confirmResponse = await fetch(
          `${process.env.NEXT_PUBLIC_API_URL}/api/upload/confirm`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              uploads: [
                {
                  object_name,
                  original_filename: file.name,
                  file_size: file.size,
                },
              ],
            }),
          },
        );

        if (!confirmResponse.ok) throw new Error("Failed to confirm upload");

        const confirmData = await confirmResponse.json();

        if (confirmData.processed_files?.length) {
          for (const processedFile of confirmData.processed_files) {
            const csvInfo = processedFile.presigned_urls?.csv;
            const excelInfo = processedFile.presigned_urls?.excel;

            if (preferredDownloadFormat === "csv" && csvInfo?.object_name) {
              await downloadCSV(
                csvInfo.object_name,
                processedFile.filename.replace(".pdf", ".csv"),
              );
            } else if (
              preferredDownloadFormat === "excel" &&
              excelInfo?.object_name
            ) {
              await downloadExcel(
                excelInfo.object_name,
                processedFile.filename.replace(".pdf", ".xlsx"),
              );
            }
          }
        }

        await refreshDocuments();

        setUploadStatus("success");
        setTimeout(() => setUploadStatus("idle"), 2000);
      } catch (error) {
        setUploadStatus("error");
        setUploadErrorMessage(
          error instanceof Error ? error.message : "Upload failed",
        );
      }
    },
    [refreshDocuments, preferredDownloadFormat, downloadCSV, downloadExcel],
  );

  return (
    <UploadContext.Provider
      value={{
        // Document Management
        uploadedDocuments,
        deleteDocument,
        deleteMultipleDocuments,
        clearAllDocuments,
        refreshDocuments,
        isLoading,
        customCriteria,
        setCustomCriteria,

        // Selection for analysis
        selectedDocuments,
        selectDocument,
        deselectDocument,
        clearSelection,
        isDocumentSelected,

        // File uploads
        uploadFile,
        uploadStatus,
        uploadErrorMessage,
        uploadedFileObject,
        setUploadedFileObject,

        // File downloads
        downloadCSV,
        downloadExcel,
        preferredDownloadFormat,
        setPreferredDownloadFormat,
      }}
    >
      {children}
    </UploadContext.Provider>
  );
}

/* Custom Hook */
export function useUpload() {
  const context = useContext(UploadContext);
  if (context === undefined) {
    throw new Error("useUpload must be used within an UploadProvider");
  }
  return context;
}
