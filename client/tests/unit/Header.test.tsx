import React from "react";
import { render, screen } from "@testing-library/react";
import Header from "../../src/app/components/Header";

describe("Header Component", () => {
  const defaultProps = {
    isSidebarCollapsed: false,
    onAgentChange: jest.fn(),
    onModelChange: jest.fn(),
  };

  afterEach(() => {
    jest.clearAllMocks();
  });

  describe("Rendering", () => {
    it("renders header element", () => {
      render(<Header {...defaultProps} />);

      const header = screen.getByRole("banner");
      expect(header).toBeInTheDocument();
      expect(header).toHaveClass("header");
    });

    it("applies default sidebar state class", () => {
      render(<Header {...defaultProps} />);

      const header = screen.getByRole("banner");
      expect(header).not.toHaveClass("sidebar-collapsed");
    });

    it("applies collapsed sidebar class when collapsed", () => {
      render(<Header {...defaultProps} isSidebarCollapsed={true} />);

      const header = screen.getByRole("banner");
      expect(header).toHaveClass("sidebar-collapsed");
    });

    it("applies expanded sidebar class when not collapsed", () => {
      render(<Header {...defaultProps} isSidebarCollapsed={false} />);

      const header = screen.getByRole("banner");
      expect(header).not.toHaveClass("sidebar-collapsed");
    });
  });

  describe("Props Handling", () => {
    it("handles missing optional props", () => {
      render(<Header />);

      const header = screen.getByRole("banner");
      expect(header).toBeInTheDocument();
      expect(header).toHaveClass("header");
      expect(header).not.toHaveClass("sidebar-collapsed");
    });

    it("accepts onAgentChange callback prop", () => {
      const mockOnAgentChange = jest.fn();
      render(<Header {...defaultProps} onAgentChange={mockOnAgentChange} />);

      expect(screen.getByRole("banner")).toBeInTheDocument();
    });

    it("accepts onModelChange callback prop", () => {
      const mockOnModelChange = jest.fn();
      render(<Header {...defaultProps} onModelChange={mockOnModelChange} />);

      expect(screen.getByRole("banner")).toBeInTheDocument();
    });
  });

  describe("Accessibility", () => {
    it("has correct semantic role", () => {
      render(<Header {...defaultProps} />);

      expect(screen.getByRole("banner")).toBeInTheDocument();
    });

    it("maintains accessibility with different props", () => {
      const { rerender } = render(<Header />);
      expect(screen.getByRole("banner")).toBeInTheDocument();

      rerender(<Header isSidebarCollapsed={true} />);
      expect(screen.getByRole("banner")).toBeInTheDocument();
    });
  });
});
