# Frontend Testing Guide

This directory contains the frontend test suite for the Unambiguity application.

## Test Structure

```
tests/
├── unit/           # Unit tests for individual components and utilities
├── integration/    # Integration tests for component interactions
├── utils/          # Test utilities, mocks, and helpers
└── README.md       # This file
```

## Testing Framework

- **Jest**: Test runner and assertion library
- **React Testing Library**: Component testing utilities
- **Jest DOM**: Custom Jest matchers for DOM elements
- **User Event**: Simulate user interactions

## Running Tests

```bash
# Run all tests
npm test

# Run tests in watch mode
npm run test:watch

# Run tests with coverage
npm run test:coverage

# Run tests for CI (no watch, with coverage)
npm run test:ci
```

## Test Patterns

### Unit Tests

- Test individual components in isolation
- Test utility functions and hooks
- Mock external dependencies
- Focus on component behavior and state

### Integration Tests

- Test component interactions
- Test data flow between components
- Test API integrations (mocked)
- Test user workflows

## Writing Tests

### Component Tests

```typescript
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MyComponent } from '@/components/MyComponent'

describe('MyComponent', () => {
  it('should render correctly', () => {
    render(<MyComponent />)
    expect(screen.getByText('Expected Text')).toBeInTheDocument()
  })
})
```

### Hook Tests

```typescript
import { renderHook, act } from "@testing-library/react";
import { useMyHook } from "@/hooks/useMyHook";

describe("useMyHook", () => {
  it("should return expected values", () => {
    const { result } = renderHook(() => useMyHook());
    expect(result.current.value).toBe("expected");
  });
});
```

## Coverage Thresholds

- Branches: 70%
- Functions: 70%
- Lines: 70%
- Statements: 70%

## Best Practices

1. **Write descriptive test names** - Use "should" statements
2. **Follow AAA pattern** - Arrange, Act, Assert
3. **Mock external dependencies** - Keep tests isolated
4. **Test user behavior** - Focus on what users see and do
5. **Keep tests simple** - One assertion per test when possible
6. **Use data-testid sparingly** - Prefer accessible queries

## Mocking

### API Calls

```typescript
// Mock fetch globally in jest.setup.js or per test
global.fetch = jest
  .fn()(
    // In test
    fetch as jest.Mock,
  )
  .mockResolvedValue({
    ok: true,
    json: async () => ({ data: "test" }),
  });
```

### Next.js Router

```typescript
jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: jest.fn(),
    back: jest.fn(),
  }),
}));
```

## Common Patterns

### Testing Form Submissions

```typescript
const user = userEvent.setup()
const mockSubmit = jest.fn()

render(<Form onSubmit={mockSubmit} />)
await user.type(screen.getByLabelText('Name'), 'John Doe')
await user.click(screen.getByRole('button', { name: 'Submit' }))

expect(mockSubmit).toHaveBeenCalledWith({ name: 'John Doe' })
```

### Testing Async Components

```typescript
it('should display data after loading', async () => {
  render(<AsyncComponent />)

  expect(screen.getByText('Loading...')).toBeInTheDocument()

  await waitFor(() => {
    expect(screen.getByText('Data loaded')).toBeInTheDocument()
  })
})
```
