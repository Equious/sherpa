#!/bin/bash
# Quick dev server startup

cd "$(dirname "$0")"

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  No .env file found. Creating from .env.example..."
    cp .env.example .env
    echo "📝 Please edit .env and add your ANTHROPIC_API_KEY"
    exit 1
fi

# Load env
export $(cat .env | grep -v '#' | xargs)

# Check for API key
if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "⚠️  ANTHROPIC_API_KEY not set in .env"
    exit 1
fi

echo "🚀 Starting dev server..."
echo "📊 Using test dataset: $(wc -l < ../data/test-sample.csv) applications"
echo "💰 Scoring will be cached (cheap!)"
echo ""

# Run with reload
python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
