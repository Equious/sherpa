#!/bin/bash
# Quick frontend startup

cd "$(dirname "$0")"

# Load nvm if available
export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"
nvm use 20 2>/dev/null || true

echo "🎨 Starting Conversational Filter UI..."
echo ""

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    npm install
    echo ""
fi

echo "🚀 Starting dev server on http://localhost:3000"
echo "📡 Make sure backend is running on http://localhost:8000"
echo ""

npm run dev
