import { ReactElement } from "react";
import { render, RenderOptions } from "@testing-library/react";

// Mock Next.js router
export const mockRouter = {
  push: jest.fn(),
  replace: jest.fn(),
  prefetch: jest.fn(),
  back: jest.fn(),
  forward: jest.fn(),
  refresh: jest.fn(),
  pathname: "/",
  query: {},
  asPath: "/",
  route: "/",
};

// Mock next/navigation
jest.mock("next/navigation", () => ({
  useRouter: () => mockRouter,
  usePathname: () => "/",
  useSearchParams: () => new URLSearchParams(),
}));

// Custom render function that wraps providers if needed
const customRender = (
  ui: ReactElement,
  options?: Omit<RenderOptions, "wrapper">,
) => render(ui, options);

export * from "@testing-library/react";
export { customRender as render };

// Common test data factories
export const createMockFile = (overrides = {}) => ({
  name: "test-file.pdf",
  size: 1024,
  type: "application/pdf",
  lastModified: Date.now(),
  ...overrides,
});

export const createMockUploadResponse = (overrides = {}) => ({
  success: true,
  message: "File uploaded successfully",
  data: {
    file_id: 1,
    filename: "test-file.pdf",
    presigned_url: "https://example.com/download/test-file.pdf",
  },
  ...overrides,
});

export const createMockApiError = (overrides = {}) => ({
  success: false,
  message: "API Error",
  error: "Something went wrong",
  ...overrides,
});

// Helper to wait for async operations
export const waitForAsync = () =>
  new Promise((resolve) => setTimeout(resolve, 0));

// Helper to create fetch mock responses
export const createFetchMock = (responseData: any, options = {}) => {
  return jest.fn().mockResolvedValue({
    ok: true,
    json: async () => responseData,
    text: async () => JSON.stringify(responseData),
    status: 200,
    statusText: "OK",
    ...options,
  });
};

// Helper to create fetch error mock
export const createFetchErrorMock = (error: string, status = 500) => {
  return jest.fn().mockRejectedValue(new Error(error));
};

// Common assertions
export const expectElementToBeVisible = (element: HTMLElement) => {
  expect(element).toBeInTheDocument();
  expect(element).toBeVisible();
};

export const expectElementToBeHidden = (element: HTMLElement) => {
  expect(element).not.toBeVisible();
};

// Mock console methods for tests
export const mockConsole = () => {
  const originalConsole = { ...console };

  beforeEach(() => {
    console.log = jest.fn();
    console.error = jest.fn();
    console.warn = jest.fn();
    console.info = jest.fn();
  });

  afterEach(() => {
    Object.assign(console, originalConsole);
  });
};

// Clean up mocks after each test
afterEach(() => {
  jest.clearAllMocks();
});
