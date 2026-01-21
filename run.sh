#!/bin/bash

# Django Template Run Script
# This script: 
# - activates the virtual environment
# - runs the Django development server
# - runs the Django-Q2 cluster

set -e  # Exit on any error

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found!"
    echo "   Please run ./setup.sh first"
    exit 1
fi

# Activate virtual environment
echo "-=-=-=-=- 🔌 Activating virtual environment... -=-=-=-=- "
source venv/bin/activate

# Function to cleanup background processes on exit
cleanup() {
    echo ""
    echo "-=-=-=-=- 🛑 Shutting down... -=-=-=-=- "
    if [ ! -z "$QCLUSTER_PID" ]; then
        echo "   Stopping qcluster (PID: $QCLUSTER_PID)"
        kill $QCLUSTER_PID 2>/dev/null || true
    fi
    exit 0
}

# Set up trap to cleanup on script exit
trap cleanup SIGINT SIGTERM EXIT

# Start qcluster in the background
echo "-=-=-=-=- ⚙️  Starting Django-Q2 cluster... -=-=-=-=- "
python manage.py qcluster &
QCLUSTER_PID=$!
echo "   qcluster started (PID: $QCLUSTER_PID)"

# Wait a moment for qcluster to initialize
sleep 2

# Run the development server
echo "-=-=-=-=- 🚀 Starting Django development server... -=-=-=-=- "
echo "   Access the app at: http://127.0.0.1:8000/"
echo "   qcluster is running in the background (PID: $QCLUSTER_PID)"
echo "   Press Ctrl+C to stop both servers"
echo ""
python manage.py runserver
