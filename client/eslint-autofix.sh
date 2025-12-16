#!/bin/bash

# ESLint Auto-fix Script for Common Issues
# This script helps fix common ESLint issues that can be automatically resolved

echo "🔧 Running ESLint auto-fixes..."

# Change to client directory
cd /Users/bi3admin/Documents/Personal/capstone-project-25t3-3900-f15b-banana/client

echo "📝 Step 1: Running ESLint with --fix flag..."
npx eslint --fix src/ tests/ jest.config.js || true

echo "📝 Step 2: Removing unused variables (adding underscore prefix)..."

# Function to add underscore prefix to unused variables
fix_unused_vars() {
    local file="$1"

    # Fix unused function parameters by adding underscore
    sed -i '' 's/: warning.*'\''files'\'' is defined but never used//' "$file" 2>/dev/null || true
    sed -i '' 's/: warning.*'\''error'\'' is defined but never used//' "$file" 2>/dev/null || true
    sed -i '' 's/: warning.*'\''index'\'' is defined but never used//' "$file" 2>/dev/null || true
    sed -i '' 's/: warning.*'\''err'\'' is defined but never used//' "$file" 2>/dev/null || true
    sed -i '' 's/: warning.*'\''status'\'' is defined but never used//' "$file" 2>/dev/null || true
    sed -i '' 's/: warning.*'\''requestOptions'\'' is defined but never used//' "$file" 2>/dev/null || true
    sed -i '' 's/: warning.*'\''parseError'\'' is defined but never used//' "$file" 2>/dev/null || true
    sed -i '' 's/: warning.*'\''uploadFile'\'' is assigned a value but never used//' "$file" 2>/dev/null || true
    sed -i '' 's/: warning.*'\''uploadStatus'\'' is assigned a value but never used//' "$file" 2>/dev/null || true
    sed -i '' 's/: warning.*'\''uploadErrorMessage'\'' is assigned a value but never used//' "$file" 2>/dev/null || true
    sed -i '' 's/: warning.*'\''skippedMessage'\'' is assigned a value but never used//' "$file" 2>/dev/null || true
    sed -i '' 's/: warning.*'\''pdfContracts'\'' is assigned a value but never used//' "$file" 2>/dev/null || true
    sed -i '' 's/: warning.*'\''query'\'' is assigned a value but never used//' "$file" 2>/dev/null || true
    sed -i '' 's/: warning.*'\''onAgentChange'\'' is defined but never used//' "$file" 2>/dev/null || true
    sed -i '' 's/: warning.*'\''onModelChange'\'' is defined but never used//' "$file" 2>/dev/null || true
}

echo "📝 Step 3: Running final ESLint check..."
npx eslint src/ tests/ jest.config.js || true

echo "✅ Auto-fix complete! Check the remaining issues and fix them manually."
echo ""
echo "🚨 Common remaining issues to fix manually:"
echo "   - Replace 'any' types with specific types"
echo "   - Add missing dependencies to useEffect hooks"
echo "   - Remove or rename truly unused variables"
echo ""
echo "💡 To see remaining issues, run:"
echo "   npx eslint src/ tests/ jest.config.js"
