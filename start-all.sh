#!/bin/bash
# Start both backend and frontend servers

cd "$(dirname "$0")"

# Load nvm if available
export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"
nvm use 20 2>/dev/null || true

echo "🚀 Starting Conversational Filter System"
echo "========================================"
echo ""

# Check if API key is set
if ! grep -q "ANTHROPIC_API_KEY=" backend/.env 2>/dev/null; then
    echo "⚠️  Warning: ANTHROPIC_API_KEY not found in backend/.env"
    echo "   Edit backend/.env and add your API key before proceeding"
    exit 1
fi

# Check if API key is not empty
if grep -q 'ANTHROPIC_API_KEY=""' backend/.env 2>/dev/null; then
    echo "⚠️  Warning: ANTHROPIC_API_KEY is empty in backend/.env"
    echo "   Edit backend/.env and add your API key before proceeding"
    exit 1
fi

# Start backend in background
echo "📡 Starting backend server..."
cd backend
source venv/bin/activate
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > ../backend.log 2>&1 &
BACKEND_PID=$!
cd ..

echo "   Backend PID: $BACKEND_PID (logs: backend.log)"
sleep 2

# Start frontend
echo "🎨 Starting frontend server..."
cd frontend
npm run dev > ../frontend.log 2>&1 &
FRONTEND_PID=$!
cd ..

echo "   Frontend PID: $FRONTEND_PID (logs: frontend.log)"
echo ""
echo "✅ Both servers started!"
echo ""
echo "   Backend:  http://localhost:8000"
echo "   Frontend: http://localhost:3000"
echo ""
echo "   Logs: tail -f backend.log frontend.log"
echo ""
echo "To stop servers:"
echo "   kill $BACKEND_PID $FRONTEND_PID"
echo "   or run: pkill -P $$"
echo ""

# Keep script running and show live logs
echo "Press Ctrl+C to stop all servers"
echo ""
echo "=== Live Logs ==="
echo ""

# Trap Ctrl+C to kill child processes
trap "echo ''; echo 'Stopping servers...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT TERM

# Follow logs
tail -f backend.log frontend.log
