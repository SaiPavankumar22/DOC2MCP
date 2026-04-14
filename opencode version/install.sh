#!/bin/bash

echo "==================================="
echo "Doc2MCP Installation Script"
echo "==================================="
echo ""

echo "Creating virtual environment..."
python3 -m venv venv

echo ""
echo "Activating virtual environment..."
source venv/bin/activate

echo ""
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "Installing Playwright browsers..."
playwright install chromium

echo ""
echo "==================================="
echo "Installation complete!"
echo "==================================="
echo ""
echo "To run the application:"
echo "  1. Activate the environment: source venv/bin/activate"
echo "  2. Start the server: cd backend && python main.py"
echo "  3. Open browser: http://localhost:8000"
echo ""
