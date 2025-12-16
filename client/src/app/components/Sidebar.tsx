"use client";
import { useState, useEffect, useRef } from "react";
import { useUpload, UploadedDocument } from "../contexts/UploadContext";
import { usePathname, useRouter } from "next/navigation";

interface SidebarProps {
  isCollapsed: boolean;
  setIsCollapsed: React.Dispatch<React.SetStateAction<boolean>>;
}

/* Sideber view version */
type View = "tabs" | "documentList";

export default function Sidebar({ isCollapsed, setIsCollapsed }: SidebarProps) {
  /* Type Declaration */
  const [currentView, setCurrentView] = useState<View>("tabs");
  const [selectedForDeletion, setSelectedForDeletion] = useState<Set<string>>(
    new Set(),
  );
  const [isSlideIn, setIsSlideIn] = useState(false);
  const router = useRouter();
  const pathname = usePathname();
  const fileInputRef = useRef<HTMLInputElement>(null);

  /* Context Initialisation */
  const {
    uploadedDocuments,
    clearAllDocuments,
    deleteDocument,
    deleteMultipleDocuments,
    refreshDocuments,
    isLoading,
    selectedDocuments,
    selectDocument,
    deselectDocument,
    isDocumentSelected,
    uploadFile,
  } = useUpload();

  useEffect(() => {
    refreshDocuments();
  }, []);

  /* Document Management Handlers */
  /**
   * Handle + New Doc button click
   */
  const handleNewFileClick = () => {
    if (fileInputRef.current) {
      fileInputRef.current.click();
    }
  };

  /**
   * Hendle file selection (upload)
   * @param event
   */
  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      uploadFile(file);
      // Reset input to enable same file selection
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  };

  /**
   * Handle select all (deletion)
   */
  const handleSelectAllForDeletion = () => {
    if (selectedForDeletion.size === uploadedDocuments.length) {
      // Deselect all if all are selected
      setSelectedForDeletion(new Set());
      // Also clear analysis section
      selectedDocuments.forEach((doc) => deselectDocument(doc.id));
    } else {
      const allDocIds = new Set(uploadedDocuments.map((doc) => doc.id));
      setSelectedForDeletion(allDocIds);
      uploadedDocuments.forEach((doc) => {
        if (doc.status === "Complete" && !isDocumentSelected(doc.id)) {
          selectDocument(doc);
        }
      });
    }
  };

  /**
   * Handle clear all documents
   */
  const handleClearAll = async () => {
    if (uploadedDocuments.length > 0) {
      if (confirm(`Clear all ${uploadedDocuments.length} documents?`)) {
        await clearAllDocuments();
        setSelectedForDeletion(new Set());
      }
    }
  };

  /**
   * Handle delete single document
   * @param docId
   * @param filename
   */
  const handleDeleteDocument = async (docId: string, filename: string) => {
    if (confirm(`Delete "${filename}"?`)) {
      await deleteDocument(docId);
      const newSelected = new Set(selectedForDeletion);
      newSelected.delete(docId);
      setSelectedForDeletion(newSelected);
    }
  };

  /**
   * Handle delete selected documents
   */
  const handleDeleteSelected = async () => {
    if (selectedForDeletion.size > 0) {
      const selectedArray = Array.from(selectedForDeletion);
      if (confirm(`Delete ${selectedArray.length} selected documents?`)) {
        await deleteMultipleDocuments(selectedArray);
        setSelectedForDeletion(new Set());
      }
    }
  };

  /**
   * Handle document single click
   * Select document for analysis
   * @param document
   */
  const handleDocumentSelection = (document: UploadedDocument) => {
    if (document.status === "Complete") {
      // Toggle analysis selection
      selectDocument(document);

      // Also toggle deletion selection
      const newSelected = new Set(selectedForDeletion);
      if (newSelected.has(document.id)) {
        newSelected.delete(document.id);
      } else {
        newSelected.add(document.id);
      }
      setSelectedForDeletion(newSelected);
      console.log(`Toggle selection for: ${document.filename}`);
    }
  };

  /**
   * Handle document double click
   * Document viewing
   * @param document
   */
  const handleDocumentDoubleClick = (document: UploadedDocument) => {
    if (document.status === "Complete") {
      console.log(`Opening document: ${document.filename}`);
    }
  };

  /**
   * Activate document list view
   */
  const handleViewDocuments = () => {
    setIsSlideIn(false);
    // setCurrentView("documentList");
    setTimeout(() => {
      setCurrentView("documentList");
      setIsSlideIn(true);
    }, 300);
  };

  /**
   * Close document list view
   */
  const handleBackToTabs = () => {
    setIsSlideIn(false);
    setTimeout(() => {
      setCurrentView("tabs");
      setIsSlideIn(true);
      setSelectedForDeletion(new Set());
    }, 300);
  };

  /**
   * Handle folder click
   * @param folderName
   */
  const handleFolderClick = (folderName: string) => {
    if (folderName === "Documents") {
      handleViewDocuments();
    }
    console.log(`Clicked folder: ${folderName}`);
  };

  const documentsToShow = uploadedDocuments;

  /**
   * Document List View
   */
  if (currentView === "documentList") {
    return (
      <div className="sidebar">
        {/* Full Document List */}
        <div
          className={`document-list ${isSlideIn ? "slide-in" : "slide-out"}`}
        >
          {/* Header (back btn) */}
          <div className="document-header">
            <button
              className="back-button"
              onClick={handleBackToTabs}
              aria-label="Back to menu"
            >
              ←
            </button>
            <div className="document-page-title">Documents</div>
            {uploadedDocuments.length > 0 && (
              <button
                className="clear-all-btn"
                onClick={handleClearAll}
                aria-label="Clear all documents"
              >
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  height="25px"
                  viewBox="0 -960 960 960"
                  width="25px"
                  fill="#666666"
                >
                  <path d="M600-240v-80h160v80H600Zm0-320v-80h280v80H600Zm0 160v-80h240v80H600ZM120-640H80v-80h160v-60h160v60h160v80h-40v360q0 33-23.5 56.5T440-200H200q-33 0-56.5-23.5T120-280v-360Zm80 0v360h240v-360H200Zm0 0v360-360Z" />
                </svg>
              </button>
            )}
          </div>

          {/* Select All Checkbox */}
          {uploadedDocuments.length > 0 && (
            <div className="select-all-container">
              <label className="select-all-label">
                <input
                  type="checkbox"
                  checked={
                    selectedForDeletion.size === uploadedDocuments.length &&
                    uploadedDocuments.length > 0
                  }
                  onChange={handleSelectAllForDeletion}
                  className="select-all-checkbox"
                />
                <span className="select-all-text">
                  {selectedForDeletion.size === uploadedDocuments.length &&
                  uploadedDocuments.length > 0
                    ? "Deselect All"
                    : "Select All"}
                </span>
              </label>
              <div className="selected-actions">
                {selectedForDeletion.size > 0 && (
                  <>
                    <span className="selected-count">
                      {selectedForDeletion.size} selected
                    </span>
                    <button
                      className="delete-selected-btn"
                      onClick={handleDeleteSelected}
                      aria-label="Delete selected documents"
                    >
                      <svg
                        xmlns="http://www.w3.org/2000/svg"
                        height="24px"
                        viewBox="0 -960 960 960"
                        width="24px"
                        fill="#88888"
                      >
                        <path d="M280-120q-33 0-56.5-23.5T200-200v-520h-40v-80h200v-40h240v40h200v80h-40v520q0 33-23.5 56.5T680-120H280Zm400-600H280v520h400v-520ZM360-280h80v-360h-80v360Zm160 0h80v-360h-80v360ZM280-720v520-520Z" />
                      </svg>
                    </button>
                  </>
                )}
              </div>
            </div>
          )}

          {/* Documents Container */}
          <div className="document-list-content">
            {isLoading ? (
              <div className="empty-documents-state">
                <div className="empty-icon">⏳</div>
                <div className="empty-text">Loading documents...</div>
              </div>
            ) : documentsToShow.length === 0 ? (
              <div className="empty-documents-state">
                <div className="empty-icon">📁</div>
                <div className="empty-text">No documents uploaded yet</div>
                <div className="empty-subtext">Upload files to get started</div>
              </div>
            ) : (
              // Documents list
              <div className="documents-list">
                {documentsToShow.map((doc, index) => (
                  <div key={doc.id} className="document-item-wrapper">
                    {/* Document Item */}
                    <div
                      className={`document-item ${doc.status.toLowerCase()} ${selectedForDeletion.has(doc.id) ? "selected-for-deletion" : ""} ${isDocumentSelected(doc.id) ? "selected-for-analysis" : ""}`}
                      onDoubleClick={() => handleDocumentDoubleClick(doc)}
                      onClick={() => handleDocumentSelection(doc)}
                    >
                      {/* Checkbox (deletion) */}
                      <div className="document-checkbox-container">
                        <input
                          type="checkbox"
                          checked={isDocumentSelected(doc.id)}
                          readOnly
                          // onChange={() => handleDeletionSelection(doc.id)}
                          className="document-checkbox"
                          // onClick={(e) => e.stopPropagation()}/>
                        />
                      </div>

                      {/* Document icon and info */}
                      <div className="document-icon">
                        <svg
                          xmlns="http://www.w3.org/2000/svg"
                          height="24px"
                          viewBox="0 -960 960 960"
                          width="24px"
                          fill="#666666"
                        >
                          <path d="M320-440h320v-80H320v80Zm0 120h320v-80H320v80Zm0 120h200v-80H320v80ZM240-80q-33 0-56.5-23.5T160-160v-640q0-33 23.5-56.5T240-880h320l240 240v480q0 33-23.5 56.5T720-80H240Zm280-520v-200H240v640h480v-440H520ZM240-800v200-200 640-640Z" />
                        </svg>
                      </div>
                      <div className="document-info">
                        <div className="document-name-wrapper">
                          <div className="document-filename">
                            {doc.filename}
                          </div>

                          {/* Upload Progress Feedback*/}
                          {doc.status === "Processing" &&
                            doc.progress !== undefined && (
                              <div className="upload-progress">
                                <div className="progress-bar">
                                  <div
                                    className="progress-fill"
                                    style={{ width: `${doc.progress}%` }}
                                  ></div>
                                </div>
                                <span className="progress-text">
                                  {doc.progress}%
                                </span>
                              </div>
                            )}
                        </div>
                        <div className="document-meta">
                          <span
                            className={`document-status ${doc.status.toLowerCase()}`}
                          >
                            {doc.status}
                          </span>
                        </div>
                      </div>

                      {/* Delete Btn */}
                      <div className="document-actions">
                        <button
                          className="delete-btn"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleDeleteDocument(doc.id, doc.filename);
                          }}
                          aria-label={`Delete ${doc.filename}`}
                        >
                          <svg
                            xmlns="http://www.w3.org/2000/svg"
                            height="24px"
                            viewBox="0 -960 960 960"
                            width="24px"
                            fill="#666666"
                          >
                            <path d="m336-280 144-144 144 144 56-56-144-144 144-144-56-56-144 144-144-144-56 56 144 144-144 144 56 56ZM480-80q-83 0-156-31.5T197-197q-54-54-85.5-127T80-480q0-83 31.5-156T197-763q54-54 127-85.5T480-880q83 0 156 31.5T763-763q54 54 85.5 127T880-480q0 83-31.5 156T763-197q-54 54-127 85.5T480-80Zm0-80q134 0 227-93t93-227q0-134-93-227t-227-93q-134 0-227 93t-93 227q0 134 93 227t227 93Zm0-320Z" />
                          </svg>
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    );
  }

  // Main Sidebar View
  return (
    <div className={`sidebar ${isCollapsed ? "collapsed" : ""}`}>
      {/* Hidden File Input */}
      <input
        type="file"
        ref={fileInputRef}
        accept=".pdf,.zip"
        onChange={handleFileSelect}
        style={{ display: "none" }}
      />

      {isCollapsed ? (
        <div
          className="sidebar-title"
          onClick={() => setIsCollapsed(false)}
          style={{
            cursor: "pointer",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            height: "2.5rem",
            userSelect: "none",
          }}
        >
          <button
            className="menu-btn"
            onClick={() => setIsCollapsed(false)}
            aria-label="Expand sidebar"
          >
            ☰
          </button>
        </div>
      ) : (
        <>
          <div
            className="sidebar-title"
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
            }}
          >
            <div
              style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}
            >
              <span
                role="img"
                aria-label="folder"
                style={{ fontSize: "1.3rem" }}
              >
                ⌘
              </span>
              <span>Menu</span>
            </div>
            <button
              className="collapse-x-btn"
              onClick={() => setIsCollapsed(true)}
            >
              ✖
            </button>
          </div>

          {/* Content area */}
          <div className="sidebar-content-wrapper">
            <button className="new-file-btn" onClick={handleNewFileClick}>
              + New File
            </button>
            <div className="folder-list">
              {/* Home Folder */}
              <div
                className={`folder-item ${pathname === "/" ? "active" : ""}`}
                onClick={() => router.push("/")}
              >
                <div className="folder-name">Home</div>
              </div>

              {/* Global Search Folder */}
              <div
                className={`folder-item ${pathname === "/search" ? "active" : ""}`}
                onClick={() => router.push("/search")}
              >
                <div className="folder-name">Search</div>
              </div>

              {/* Prompt Lab Folder */}
              <div
                className={`folder-item ${pathname === "/promptlab" ? "active" : ""}`}
                onClick={() => router.push("/promptlab")}
              >
                <div className="folder-name">Prompt Lab</div>
              </div>

              {/* Documents Folder */}
              <div
                className="folder-item"
                onClick={() => handleFolderClick("Documents")}
                style={{ cursor: "pointer" }}
              >
                <div className="folder-name">
                  Documents
                  {documentsToShow.length > 0 && (
                    <span className="document-count-badge">
                      {documentsToShow.length}
                    </span>
                  )}
                </div>
              </div>

              {/* Evaluation Lab Folder */}
              <div
                className={`folder-item ${pathname === "/evaluation-lab" ? "active" : ""}`}
                onClick={() => router.push("/evaluation-lab")}
              >
                <div className="folder-name">Evaluation Lab</div>
              </div>

              {/* Data Analysis Folder */}
              <div
                className={`folder-item ${pathname === "/data-analysis" ? "active" : ""}`}
                onClick={() => router.push("/data-analysis")}
              >
                <div className="folder-name">Data Analysis</div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
