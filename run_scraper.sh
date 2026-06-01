#!/bin/bash
# Run the CBOE Put/Call Ratio Scraper

set -e

echo "================================"
echo "CBOE Put/Call Ratio Scraper"
echo "================================"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed"
    exit 1
fi

# Install dependencies if needed
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install requirements
echo "Installing requirements..."
pip install -q -r requirements.txt

# Run scraper
echo "Starting scraper..."
python3 scraper.py "$@"

echo "Done!"
