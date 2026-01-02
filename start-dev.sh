#!/bin/bash

# AI Researcher Development Startup Script

echo "🚀 Starting AI Researcher (React + FastAPI)..."
echo ""

# Check if docker-compose is available
if ! command -v docker-compose &> /dev/null; then
    echo "❌ docker-compose not found. Please install Docker and Docker Compose."
    exit 1
fi

# Check for .env file
if [ ! -f .env ]; then
    echo "⚠️  No .env file found. Creating from template..."
    if [ -f .env.example ]; then
        cp .env.example .env
        echo "✅ Created .env file. Please edit it with your API keys."
        echo ""
    fi
fi

# Check for OPENAI_API_KEY
if ! grep -q "OPENAI_API_KEY=" .env 2>/dev/null || grep -q "OPENAI_API_KEY=$" .env 2>/dev/null; then
    echo "⚠️  OPENAI_API_KEY not set in .env file"
    echo "   Please add your OpenAI API key to the .env file:"
    echo "   OPENAI_API_KEY=your_key_here"
    echo ""
fi

# Start services
echo "📦 Building and starting services..."
docker-compose up --build

echo ""
echo "✨ Services stopped."

