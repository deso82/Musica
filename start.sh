#!/bin/bash

# Musica - Startup Script
# This script starts both the backend (Django) and frontend (React) servers

echo "======================================"
echo "  Starting Musica Application"
echo "======================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Start Django backend
echo -e "${BLUE}[1/2] Starting Django Backend...${NC}"
cd backend2/musica
python manage.py runserver 0.0.0.0:8000 &
BACKEND_PID=$!
echo -e "${GREEN}✓ Backend started on http://localhost:8000${NC}"
echo "Backend PID: $BACKEND_PID"
echo ""

# Wait a bit for backend to start
sleep 3

# Start React frontend
echo -e "${BLUE}[2/2] Starting React Frontend...${NC}"
cd ../../Musica
npm run dev &
FRONTEND_PID=$!
echo -e "${GREEN}✓ Frontend started on http://localhost:5173${NC}"
echo "Frontend PID: $FRONTEND_PID"
echo ""

echo "======================================"
echo "  Musica Application is Running!"
echo "======================================"
echo ""
echo "Backend API:  http://localhost:8000"
echo "Frontend UI:  http://localhost:5173"
echo ""
echo "Press Ctrl+C to stop both servers"
echo ""

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "Shutting down servers..."
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    echo "Servers stopped."
    exit 0
}

# Trap Ctrl+C and cleanup
trap cleanup INT TERM

# Wait for processes
wait
