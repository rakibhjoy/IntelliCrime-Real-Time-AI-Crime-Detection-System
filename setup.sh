#!/bin/bash
# ============================================
# IntelliCrime - Quick Setup Script
# ============================================

echo "🛡️  IntelliCrime Setup"
echo "========================"
echo ""

# Check Python
if ! command -v python &> /dev/null; then
    echo "❌ Python not found. Please install Python 3.10+"
    exit 1
fi

echo "✅ Python found: $(python --version)"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
fi

# Activate venv
source venv/bin/activate 2>/dev/null || source venv/Scripts/activate 2>/dev/null

# Install dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt

# Run migrations
echo "🗄️  Setting up database..."
python manage.py makemigrations dashboard
python manage.py migrate

# Setup default data
echo "👤 Creating default users..."
python manage.py setup_intellicrime --demo

echo ""
echo "============================================"
echo "🚀 Setup Complete!"
echo "============================================"
echo ""
echo "To start the server:"
echo "  python manage.py runserver"
echo ""
echo "Dashboard: http://127.0.0.1:8000/"
echo "Admin:     admin / admin1234"
echo "Officer:   officer / officer1234"
echo ""
