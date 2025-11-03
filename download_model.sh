#!/bin/bash
# DreamOmni2 Model Download Script
# This script downloads the model files using huggingface-cli

set -e  # Exit on error

echo "================================"
echo "DreamOmni2 Model Download"
echo "================================"
echo ""

# Activate virtual environment
source venv/bin/activate

# Check if huggingface-cli is available
if ! command -v huggingface-cli &> /dev/null; then
    echo "❌ Error: huggingface-cli not found!"
    echo "Please run: pip install huggingface-hub"
    exit 1
fi

echo "✓ huggingface-cli is available"
echo ""

# Download the model
echo "📥 Downloading DreamOmni2 model from xiabs/DreamOmni2..."
echo "This may take a while depending on your internet connection."
echo ""

# Modern command (without deprecated flags)
huggingface-cli download xiabs/DreamOmni2 --local-dir ./models

echo ""
echo "================================"
echo "✅ Download Complete!"
echo "================================"
echo "Model files are located in: ./models/"


