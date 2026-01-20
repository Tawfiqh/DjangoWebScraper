#!/bin/bash

# Django Template Run Script
# This script activates the virtual environment and runs the Django development server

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

# Run the development server
echo "-=-=-=-=- 🚀 Starting Django development server... -=-=-=-=- "
echo "   Access the app at: http://127.0.0.1:8000/"
echo "   Press Ctrl+C to stop the server"
echo ""
python manage.py runserver
