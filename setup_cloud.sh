#!/bin/bash
# Quick Setup for Cloud Training with 2x T4 GPUs

echo "🚀 AstroML Cloud Training Setup"
echo "================================"
echo ""

# Install Python dependencies
echo "📦 Installing dependencies..."
pip install -q pyngrok flask-socketio python-socketio torch torchvision torchaudio

# Check for CUDA
echo ""
echo "🎮 Checking CUDA/GPU..."
python3 -c "
import torch
print(f'CUDA Available: {torch.cuda.is_available()}')
if torch.cuda.is_available():
    print(f'GPU Count: {torch.cuda.device_count()}')
    for i in range(torch.cuda.device_count()):
        print(f'  GPU {i}: {torch.cuda.get_device_name(i)}')
else:
    print('⚠️  No CUDA GPUs detected!')
"

# Check for ngrok token
echo ""
if [ -z "$NGROK_AUTH_TOKEN" ]; then
    echo "⚠️  NGROK_AUTH_TOKEN not set!"
    echo "   Get your token from: https://dashboard.ngrok.com/get-started/your-authtoken"
    echo "   Then run: export NGROK_AUTH_TOKEN='your_token_here'"
    echo ""
    read -p "Enter your ngrok token now (or press Enter to skip): " token
    if [ ! -z "$token" ]; then
        export NGROK_AUTH_TOKEN="$token"
        echo "export NGROK_AUTH_TOKEN='$token'" >> ~/.bashrc
        echo "✅ Token saved to ~/.bashrc"
    fi
else
    echo "✅ NGROK_AUTH_TOKEN is set"
fi

echo ""
echo "================================"
echo "✅ Setup complete!"
echo ""
echo "🚀 Ready to train! Try:"
echo "   python3 train_cloud.py --satellites 48 --episodes 3000"
echo ""
