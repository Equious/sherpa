#!/bin/bash
# Complete setup for Conversational Filter system

set -e

echo "🚀 Setting up Conversational Filter System"
echo "=========================================="
echo ""

# Backend setup
echo "📦 Setting up backend..."
cd backend

if [ ! -d "venv" ]; then
    echo "  Creating Python virtual environment..."
    python3 -m venv venv
fi

echo "  Activating virtual environment..."
source venv/bin/activate

echo "  Installing Python dependencies..."
pip install -q -r requirements.txt

if [ ! -f ".env" ]; then
    echo "  Creating .env file from template..."
    cp .env.example .env
    echo ""
    echo "⚠️  IMPORTANT: Edit backend/.env and add your ANTHROPIC_API_KEY"
    echo ""
fi

cd ..

# Frontend setup
echo "📦 Setting up frontend..."
cd frontend

if [ ! -d "node_modules" ]; then
    echo "  Installing Node dependencies..."
    npm install
else
    echo "  Dependencies already installed ✓"
fi

cd ..

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit backend/.env and add your ANTHROPIC_API_KEY"
echo "2. Start backend:  cd backend && ./run_dev.sh"
echo "3. Start frontend: cd frontend && ./start.sh"
echo ""
echo "Test with small dataset first (50 applications, instant):"
echo "  cd backend && python test_api.py"
echo ""
