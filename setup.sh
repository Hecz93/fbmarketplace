#!/bin/bash

echo "🚀 Restarting Digital Arbitrage Setup..."

# 0. Clean up potential broken installs
if [ -d "venv" ]; then
    echo "🧹 Removing broken virtual environment..."
    rm -rf venv
fi

# 1. Create Virtual Environment
echo "🛡️  Creating safe virtual environment..."
python3 -m venv venv

# Check if venv creation succeeded
if [ ! -f "venv/bin/activate" ]; then
    echo "❌ Error: Could not create virtual environment."
    echo "👉 Please run this command to fix your system:"
    echo "   sudo apt install -y python3.11-venv"
    exit 1
fi

# 2. Activate
source venv/bin/activate

# 3. Install Dependencies
echo "📦 Installing Python Libraries..."
pip install Flask flask-cors playwright pandas requests

# 4. Browsers
echo "🌐 Installing Browsers..."
playwright install

# 5. LocalTunnel
if ! command -v lt &> /dev/null
then
    echo "tunnel Installing LocalTunnel..."
    npm install -g localtunnel
fi

# 6. Start Script
echo "#!/bin/bash" > start.sh
echo "source venv/bin/activate" >> start.sh
echo "python3 agent.py" >> start.sh
chmod +x start.sh

echo "✅ Setup Complete!"
echo "👉 Run: ./start.sh"
