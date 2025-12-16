# Client Pre-commit Configuration

This directory contains the frontend pre-commit configuration for the Unambiguity application.

## Setup

The pre-commit hooks are automatically configured through `.client-pre-commit-config.yml` and integrated into the GitHub Actions workflow.

## Pre-commit Hooks

### 1. Basic Hygiene Checks

- **end-of-file-fixer**: Ensures files end with newlines
- **trailing-whitespace**: Removes trailing whitespace
- **check-merge-conflict**: Prevents committing merge conflict markers
- **check-yaml**: Validates YAML syntax
- **check-json**: Validates JSON syntax

### 2. Code Formatting

- **Prettier**: Formats JavaScript, TypeScript, CSS, HTML, JSON, Markdown, and YAML files
- **Configuration**: `.prettierrc` and `.prettierignore`
- **Auto-fix**: Automatically formats code on commit

### 3. Code Quality

- **ESLint**: Lints JavaScript and TypeScript files
- **Configuration**: Uses Next.js ESLint config
- **Auto-fix**: Automatically fixes linting issues where possible

### 4. Type Safety

- **TypeScript**: Type checking with `tsc --noEmit`
- **Configuration**: Uses project `tsconfig.json`

### 5. Testing

- **Jest**: Runs unit tests only (fast tests)
- **Pattern**: Only runs tests in `tests/unit/` directory
- **Coverage**: No coverage requirements in pre-commit (for speed)

### 6. Build Validation (Optional)

- **Next.js Build**: Full build check (manual stage only)
- **Usage**: Run with `pre-commit run nextjs-build-check --hook-stage manual`

## Available Scripts

```bash
# Format code with Prettier
npm run format

# Check formatting without changes
npm run format:check

# Lint with ESLint
npm run lint

# Lint and auto-fix issues
npm run lint:fix

# Type check TypeScript
npm run type-check

# Run tests
npm test

# Run unit tests only
npm test -- --testPathPattern=unit

# Run tests with coverage
npm run test:coverage
```

## GitHub Actions Integration

The client pre-commit hooks are integrated into `.github/workflows/pre-commit.yml`:

```yaml
client-pre-commit:
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v5
    - uses: actions/setup-node@v4
      with:
        node-version: "20"
        cache: "npm"
    - name: Install dependencies
      run: cd client && npm ci
    - name: Run pre-commit hooks
      uses: pre-commit/action@v3.0.1
      with:
        extra_args: --all-files --config .client-pre-commit-config.yml
```

## Local Development

### Install Pre-commit

```bash
pip install pre-commit
```

### Install Git Hooks

```bash
pre-commit install --config .client-pre-commit-config.yml
```

### Run Manually

```bash
# Run all hooks on all files
pre-commit run --all-files --config .client-pre-commit-config.yml

# Run specific hook
pre-commit run prettier --config .client-pre-commit-config.yml

# Run on staged files only
pre-commit run --config .client-pre-commit-config.yml
```

## Configuration Files

- `.client-pre-commit-config.yml` - Pre-commit hook configuration
- `.prettierrc` - Prettier formatting rules
- `.prettierignore` - Files to exclude from Prettier
- `eslint.config.mjs` - ESLint configuration
- `tsconfig.json` - TypeScript configuration
- `jest.config.js` - Jest testing configuration

## Best Practices

1. **Commit Early, Commit Often**: Pre-commit hooks run fast (< 30s typically)
2. **Fix Issues Locally**: Address linting/formatting issues before pushing
3. **Type Safety**: Ensure TypeScript types are correct
4. **Test Coverage**: Write tests for new components and functions
5. **Code Review**: Pre-commit is not a substitute for code review

## Troubleshooting

### Hook Failures

- Check the specific hook output for details
- Fix issues and commit again
- Use `git commit --no-verify` only in emergencies

### Performance

- Hooks are configured to run only on relevant files
- Unit tests only (integration tests run in CI)
- Type checking uses `--noEmit` for speed

### Prettier vs ESLint Conflicts

- Prettier handles formatting
- ESLint handles code quality
- Configuration is aligned to prevent conflicts
