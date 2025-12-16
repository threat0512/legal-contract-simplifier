import { renderHook, act } from "@testing-library/react";
import { useLoadingProgress } from "@/hooks/useLoadingProgress";

describe("useLoadingProgress Hook", () => {
  it("should initialize with default values", () => {
    const { result } = renderHook(() => useLoadingProgress());

    expect(result.current.isLoading).toBe(false);
    expect(result.current.stage).toBe("");
    expect(result.current.progress).toBe(0);
  });

  it("should start loading with default values", () => {
    const { result } = renderHook(() => useLoadingProgress());

    act(() => {
      result.current.startLoading();
    });

    expect(result.current.isLoading).toBe(true);
    expect(result.current.stage).toBe("Starting...");
    expect(result.current.progress).toBe(0);
  });

  it("should start loading with custom values", () => {
    const { result } = renderHook(() => useLoadingProgress());

    act(() => {
      result.current.startLoading("Custom stage", 25);
    });

    expect(result.current.isLoading).toBe(true);
    expect(result.current.stage).toBe("Custom stage");
    expect(result.current.progress).toBe(25);
  });

  it("should update progress and stage", () => {
    const { result } = renderHook(() => useLoadingProgress());

    act(() => {
      result.current.startLoading();
    });

    act(() => {
      result.current.updateProgress("Processing files", 50);
    });

    expect(result.current.isLoading).toBe(true);
    expect(result.current.stage).toBe("Processing files");
    expect(result.current.progress).toBe(50);
  });

  it("should complete loading", async () => {
    const { result } = renderHook(() => useLoadingProgress());

    act(() => {
      result.current.startLoading("Initial stage", 30);
    });

    await act(async () => {
      await result.current.completeLoading();
    });

    expect(result.current.isLoading).toBe(false);
    expect(result.current.stage).toBe("");
    expect(result.current.progress).toBe(0);
  });

  it("should reset loading state", () => {
    const { result } = renderHook(() => useLoadingProgress());

    act(() => {
      result.current.startLoading("Some stage", 75);
    });

    act(() => {
      result.current.resetLoading();
    });

    expect(result.current.isLoading).toBe(false);
    expect(result.current.stage).toBe("");
    expect(result.current.progress).toBe(0);
  });

  it("should handle multiple progress updates", () => {
    const { result } = renderHook(() => useLoadingProgress());

    act(() => {
      result.current.startLoading("Initial", 0);
    });

    act(() => {
      result.current.updateProgress("Step 1", 25);
    });

    act(() => {
      result.current.updateProgress("Step 2", 50);
    });

    act(() => {
      result.current.updateProgress("Step 3", 75);
    });

    expect(result.current.isLoading).toBe(true);
    expect(result.current.stage).toBe("Step 3");
    expect(result.current.progress).toBe(75);
  });
});
