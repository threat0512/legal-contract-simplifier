import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import LoadingProgress, {
  LoadingProgressProps,
} from "@/app/components/LoadingProgress";

describe("LoadingProgress Component", () => {
  const defaultProps: LoadingProgressProps = {
    isLoading: true,
    stage: "processing",
    progress: 50,
  };

  it("should not render when isLoading is false", () => {
    render(<LoadingProgress {...defaultProps} isLoading={false} />);

    expect(screen.queryByText("Processing...")).not.toBeInTheDocument();
  });

  it("should render loading modal when isLoading is true", () => {
    render(<LoadingProgress {...defaultProps} />);

    expect(screen.getByText("Processing...")).toBeInTheDocument();
    expect(screen.getByText("processing")).toBeInTheDocument();
  });

  it("should display default title and message", () => {
    render(<LoadingProgress {...defaultProps} />);

    expect(screen.getByText("Processing...")).toBeInTheDocument();
    expect(
      screen.getByText("Please wait while we process your request."),
    ).toBeInTheDocument();
  });

  it("should display custom title and message when provided", () => {
    const customTitle = "Custom Title";
    const customMessage = "Custom message here";

    render(
      <LoadingProgress
        {...defaultProps}
        title={customTitle}
        message={customMessage}
      />,
    );

    expect(screen.getByText(customTitle)).toBeInTheDocument();
    expect(screen.getByText(customMessage)).toBeInTheDocument();
  });

  it("should display current stage", () => {
    const stage = "Analyzing documents";

    render(<LoadingProgress {...defaultProps} stage={stage} />);

    expect(screen.getByText(stage)).toBeInTheDocument();
  });

  it("should display progress percentage", () => {
    const progress = 75;

    render(<LoadingProgress {...defaultProps} progress={progress} />);

    expect(screen.getByText("75%")).toBeInTheDocument();
  });

  it("should render cancel button when onCancel is provided", () => {
    const mockCancel = jest.fn();

    render(<LoadingProgress {...defaultProps} onCancel={mockCancel} />);

    expect(screen.getByText("Cancel")).toBeInTheDocument();
  });

  it("should not render cancel button when onCancel is not provided", () => {
    render(<LoadingProgress {...defaultProps} />);

    expect(screen.queryByText("Cancel")).not.toBeInTheDocument();
  });

  it("should call onCancel when cancel button is clicked", async () => {
    const user = userEvent.setup();
    const mockCancel = jest.fn();

    render(<LoadingProgress {...defaultProps} onCancel={mockCancel} />);

    const cancelButton = screen.getByText("Cancel");
    await user.click(cancelButton);

    expect(mockCancel).toHaveBeenCalledTimes(1);
  });

  it("should handle progress bounds correctly", () => {
    const { rerender } = render(
      <LoadingProgress {...defaultProps} progress={0} />,
    );
    expect(screen.getByText("0%")).toBeInTheDocument();

    rerender(<LoadingProgress {...defaultProps} progress={100} />);
    expect(screen.getByText("100%")).toBeInTheDocument();
  });
});
