# 🌐 Cloud Training Setup Guide

## For 2x T4 GPU Setup on Cloud Provider

This guide helps you set up remote access to your training dashboard using ngrok.

## Quick Setup

### 1. Install Dependencies

```bash
pip install pyngrok flask-socketio python-socketio
```

### 2. Get Ngrok Auth Token (Free)

1. Sign up at: https://ngrok.com/
2. Go to: https://dashboard.ngrok.com/get-started/your-authtoken
3. Copy your auth token

### 3. Set Environment Variable

```bash
export NGROK_AUTH_TOKEN="your_token_here"
```

Or add to your `~/.bashrc` or `~/.zshrc`:
```bash
echo 'export NGROK_AUTH_TOKEN="your_token_here"' >> ~/.bashrc
source ~/.bashrc
```

## Training with Ngrok

### Basic Usage

```bash
python3 train.py \
  --satellites 48 \
  --episodes 3000 \
  --use-ngrok
```

This will:
- ✅ Start training on your cloud GPUs
- ✅ Create public HTTPS URL for dashboard
- ✅ Print URL you can access from anywhere

### Full Command (2x T4 GPUs)

```bash
python3 train.py \
  --algorithm ppo \
  --satellites 48 \
  --episodes 3000 \
  --hidden-dim 512 \
  --num-heads 8 \
  --batch-size 256 \
  --save-interval 500 \
  --checkpoint-dir checkpoints \
  --use-ngrok
```

## Expected Output

```
╔══════════════════════════════════════════════════════════════════╗
║                    🛰️  ASTROML TRAINING  🛰️                     ║
╚══════════════════════════════════════════════════════════════════╝

🚀 Training Configuration
┌─────────────────────┬───────────┐
│ Algorithm           │ PPO       │
│ Satellites          │ 48        │
│ Episodes            │ 3000      │
│ GPUs                │ 2x T4     │
└─────────────────────┴───────────┘

======================================================================
🌐 NGROK TUNNEL ACTIVE
======================================================================

📡 Public URL: https://abc123.ngrok.io
🔒 Secure HTTPS access from anywhere!

💡 Share this URL to view dashboard remotely
======================================================================

📊 Dashboard URLs:
   Local: http://localhost:8000
   Public: https://abc123.ngrok.io

🎮 Training started on 2x T4 GPUs...
```

## Multi-GPU Training

### Automatic GPU Detection

The code will automatically detect and use both T4 GPUs:

```python
# Automatically uses DataParallel for 2 GPUs
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
if torch.cuda.device_count() > 1:
    print(f"Using {torch.cuda.device_count()} GPUs!")
    model = nn.DataParallel(model)
```

### Monitor GPU Usage

In a separate SSH session:

```bash
watch -n 1 nvidia-smi
```

You should see:
```
+-----------------------------------------------------------------------------+
| NVIDIA-SMI 525.xx       Driver Version: 525.xx       CUDA Version: 12.0    |
|-------------------------------+----------------------+----------------------+
| GPU  Name        Persistence-M| Bus-Id        Disp.A | Volatile Uncorr. ECC |
| Fan  Temp  Perf  Pwr:Usage/Cap|         Memory-Usage | GPU-Util  Compute M. |
|===============================+======================+======================|
|   0  Tesla T4            Off  | 00000000:00:04.0 Off |                    0 |
| N/A   45C    P0    28W /  70W |  10240MiB / 15360MiB |     95%      Default |
+-------------------------------+----------------------+----------------------+
|   1  Tesla T4            Off  | 00000000:00:05.0 Off |                    0 |
| N/A   46C    P0    29W /  70W |  10240MiB / 15360MiB |     94%      Default |
+-------------------------------+----------------------+----------------------+
```

## Performance Expectations (2x T4)

### 48 Satellites, 3000 Episodes

| Metric | Value |
|--------|-------|
| **Training Time** | 4-5 hours |
| **Speed** | ~10x faster than CPU |
| **GPU Utilization** | 90-95% per GPU |
| **Memory per GPU** | ~10-12 GB |
| **Final Coverage** | 90-92% |
| **Final Reward** | -0.6 to -0.8 |

### Timeline

- **Hour 1**: Episodes 0-800, Reward -60 → -10
- **Hour 2**: Episodes 800-1600, Reward -10 → -3
- **Hour 3**: Episodes 1600-2400, Reward -3 → -1
- **Hour 4**: Episodes 2400-3000, Reward -1 → -0.7

## Troubleshooting

### Ngrok Not Found

```bash
pip install pyngrok
```

### Auth Token Not Set

```bash
export NGROK_AUTH_TOKEN="your_token_here"
```

### Can't Access Dashboard

1. Check ngrok URL in terminal output
2. Try refreshing browser
3. Check firewall rules on cloud provider
4. Verify ngrok tunnel is active: `curl http://localhost:8000`

### GPU Not Detected

```bash
# Check CUDA
python3 -c "import torch; print(torch.cuda.is_available())"
python3 -c "import torch; print(torch.cuda.device_count())"

# Should show:
# True
# 2
```

### Out of Memory

Reduce batch size:
```bash
--batch-size 128  # Instead of 256
```

Or reduce hidden dimension:
```bash
--hidden-dim 384  # Instead of 512
```

## Security Notes

### Ngrok Free Tier

- ✅ HTTPS encryption
- ✅ Random URL each time
- ⚠️  URL expires when training ends
- ⚠️  Anyone with URL can access dashboard

### Ngrok Paid Tier

- ✅ Custom domains
- ✅ Password protection
- ✅ Persistent URLs
- ✅ IP whitelisting

To use paid features:
```bash
python3 train.py --satellites 48 --use-ngrok --ngrok-domain=my-training.ngrok.io
```

## Cloud Provider Specific

### Google Colab

```python
# In notebook cell:
!pip install pyngrok
!ngrok authtoken YOUR_TOKEN

# Then run training
!python3 train.py --satellites 48 --use-ngrok
```

### AWS EC2

```bash
# SSH into instance
ssh -i key.pem ubuntu@ec2-xx-xx-xx-xx.compute.amazonaws.com

# Install dependencies
pip install pyngrok

# Set auth token
export NGROK_AUTH_TOKEN="your_token"

# Run training
python3 train.py --satellites 48 --use-ngrok
```

### Lambda Labs

```bash
# SSH into instance
ssh ubuntu@lambda-instance.com

# Everything same as above
pip install pyngrok
export NGROK_AUTH_TOKEN="your_token"
python3 train.py --satellites 48 --use-ngrok
```

## Tips for Long Training

### Run in Screen/Tmux

```bash
# Start screen session
screen -S training

# Run training
python3 train.py --satellites 48 --use-ngrok

# Detach: Ctrl+A, then D
# Reattach: screen -r training
```

### Log Output

```bash
python3 train.py --satellites 48 --use-ngrok 2>&1 | tee training.log
```

### Monitor Remotely

1. Open ngrok URL in browser
2. Watch dashboard update in real-time
3. Check from phone, tablet, anywhere!

## Example Full Workflow

```bash
# 1. SSH into cloud instance
ssh ubuntu@your-gpu-instance.com

# 2. Setup environment
cd AstroML
pip install pyngrok flask-socketio
export NGROK_AUTH_TOKEN="your_token"

# 3. Start training in screen
screen -S training
python3 train.py \
  --satellites 48 \
  --episodes 3000 \
  --hidden-dim 512 \
  --batch-size 256 \
  --use-ngrok 2>&1 | tee training.log

# 4. Copy ngrok URL from output
# Example: https://abc123.ngrok.io

# 5. Detach from screen
# Press: Ctrl+A, then D

# 6. Exit SSH
exit

# 7. Open ngrok URL in your browser
# Watch training from anywhere!

# 8. Later, check progress
ssh ubuntu@your-gpu-instance.com
screen -r training
```

## Recommended Setup (2x T4)

```bash
python3 train.py \
  --algorithm ppo \
  --satellites 48 \
  --episodes 3000 \
  --hidden-dim 512 \
  --num-heads 8 \
  --batch-size 256 \
  --lr 3e-4 \
  --save-interval 500 \
  --checkpoint-dir checkpoints \
  --use-ngrok
```

**Expected**: 4-5 hours, 90%+ coverage, amazing results! 🚀

---

**Happy Cloud Training! 🌟**
