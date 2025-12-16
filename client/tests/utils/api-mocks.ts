/**
 * API testing utilities for mocking HTTP requests
 */

export interface ApiResponse<T = any> {
  success: boolean;
  message?: string;
  data?: T;
  error?: string;
}

export class MockApiClient {
  private baseUrl: string;

  constructor(baseUrl = "http://localhost:5001") {
    this.baseUrl = baseUrl;
  }

  // Mock successful upload response
  mockUploadSuccess = (filename: string, fileId: number = 1) => ({
    success: true,
    message: "File uploaded successfully",
    data: {
      file_id: fileId,
      filename,
      presigned_url: `${this.baseUrl}/download/${filename}`,
    },
  });

  // Mock upload error response
  mockUploadError = (message = "Upload failed") => ({
    success: false,
    message,
    error: "UPLOAD_ERROR",
  });

  // Mock file listing response
  mockFileListSuccess = (
    files: Array<{ id: number; name: string; size: number }> = [],
  ) => ({
    success: true,
    data: {
      files: files.map((file) => ({
        ...file,
        upload_date: new Date().toISOString(),
        status: "completed",
      })),
    },
  });

  // Mock search results
  mockSearchSuccess = (query: string, results: any[] = []) => ({
    success: true,
    data: {
      query,
      results,
      total: results.length,
    },
  });

  // Mock evaluation results
  mockEvaluationSuccess = (evaluationId: string, results: any = {}) => ({
    success: true,
    data: {
      evaluation_id: evaluationId,
      results,
      status: "completed",
    },
  });

  // Create a fetch mock for specific endpoint
  createFetchMock = (
    endpoint: string,
    response: any,
    options: { status?: number; delay?: number } = {},
  ) => {
    const { status = 200, delay = 0 } = options;

    return jest
      .fn()
      .mockImplementation((url: string, requestOptions?: RequestInit) => {
        if (url.includes(endpoint)) {
          return new Promise((resolve) => {
            setTimeout(() => {
              resolve({
                ok: status >= 200 && status < 300,
                status,
                statusText: status === 200 ? "OK" : "Error",
                json: () => Promise.resolve(response),
                text: () => Promise.resolve(JSON.stringify(response)),
              });
            }, delay);
          });
        }

        // Default to success for unmatched URLs
        return Promise.resolve({
          ok: true,
          status: 200,
          json: () => Promise.resolve({ success: true }),
        });
      });
  };

  // Create error mock for network failures
  createNetworkErrorMock = (endpoint: string, error = "Network Error") => {
    return jest.fn().mockImplementation((url: string) => {
      if (url.includes(endpoint)) {
        return Promise.reject(new Error(error));
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    });
  };
}

// Default instance
export const mockApi = new MockApiClient();

// Common test scenarios
export const testScenarios = {
  // File upload scenarios
  uploadSuccess: (filename = "test.pdf") => mockApi.mockUploadSuccess(filename),
  uploadError: (message = "File too large") => mockApi.mockUploadError(message),
  uploadNetworkError: () => mockApi.createNetworkErrorMock("/api/upload"),

  // File management scenarios
  fileListEmpty: () => mockApi.mockFileListSuccess([]),
  fileListWithFiles: () =>
    mockApi.mockFileListSuccess([
      { id: 1, name: "document1.pdf", size: 1024 },
      { id: 2, name: "document2.pdf", size: 2048 },
    ]),

  // Search scenarios
  searchNoResults: (query = "test") => mockApi.mockSearchSuccess(query, []),
  searchWithResults: (query = "contract") =>
    mockApi.mockSearchSuccess(query, [
      { id: 1, sentence: "This is a contract clause", file: "contract.pdf" },
      { id: 2, sentence: "Another contract term", file: "agreement.pdf" },
    ]),

  // Evaluation scenarios
  evaluationComplete: (id = "eval-123") =>
    mockApi.mockEvaluationSuccess(id, {
      accuracy: 0.95,
      total_samples: 100,
      correct_predictions: 95,
    }),
};
