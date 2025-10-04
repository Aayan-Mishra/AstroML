# 🚀 Quick Start: Cloud Training with 2x T4 GPUs

## Setup (One Time)

```bash
# 1. SSH into your cloud instance
ssh ubuntu@your-gpu-instance.com

# 2. Clone/upload your code
cd AstroML

# 3. Run setup script
./setup_cloud.sh

# 4. Set ngrok token
export NGROK_AUTH_TOKEN="your_token_here"
```

## Training Commands

### Recommended: 48 Satellites (4-5 hours)
```bash
python3 train_cloud.py --satellites 48 --episodes 3000
```

### Ambitious: 64 Satellites (8-10 hours)
```bash
python3 train_cloud.py \
  --satellites 64 \
  --episodes 4000 \
  --hidden-dim 768 \
  --num-heads 12 \
  --batch-size 512
```

### Maximum: 96 Satellites (12-15 hours)
```bash
python3 train_cloud.py \
  --satellites 96 \
  --episodes 5000 \
  --hidden-dim 1024 \
  --num-heads 16 \
  --batch-size 512
```

## What You'll See

```
🌐 SETTING UP NGROK TUNNELS
======================================================================

📊 Dashboard: https://abc123.ngrok.io
🎨 Visualization: https://def456.ngrok.io

🔒 Secure HTTPS access from anywhere!
💡 Share these URLs to view training remotely
======================================================================

📝 URLs saved to: ngrok_urls.txt

🚀 Starting training...
   Command: python3 train.py --algorithm ppo --satellites 48 ...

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

Using 2 GPUs!
```

## Access Dashboard

Open the ngrok URL in your browser from **anywhere**:
- Laptop
- Phone
- Tablet
- Any device with internet!

## Monitor GPUs

In another SSH session:
```bash
watch -n 1 nvidia-smi
```

## Long Training (Detached)

Use `screen` or `tmux`:

```bash
# Start screen
screen -S training

# Run training
python3 train_cloud.py --satellites 48 --episodes 3000

# Detach: Ctrl+A then D
# Reattach later: screen -r training
```

## Performance Expectations (2x T4)

| Satellites | Time | Coverage | VRAM/GPU |
|------------|------|----------|----------|
| 48 | 4-5h | 90-92% | 10-12 GB |
| 64 | 8-10h | 92-95% | 13-15 GB |
| 96 | 12-15h | 95-97% | 14-16 GB |

## Tips

### Save Checkpoints More Often
```bash
python3 train_cloud.py --satellites 48 --save-interval 250
```

### Higher Learning Rate (faster but less stable)
```bash
python3 train_cloud.py --satellites 48 --lr 5e-4
```

### Larger Batch (more stable, uses more VRAM)
```bash
python3 train_cloud.py --satellites 48 --batch-size 384
```

## After Training

Your checkpoints will be in `./checkpoints/`

Download them:
```bash
# From your local machine:
scp -r ubuntu@your-gpu-instance.com:~/AstroML/checkpoints ./
```

Then visualize locally:
```bash
python3 visualize_checkpoint.py --list
python3 visualize_checkpoint.py --checkpoint checkpoints/best_agent_0_...pth
```

## Cost Optimization

### 2x T4 Pricing (rough estimates)
- Google Cloud: ~$0.70/hour
- AWS: ~$1.20/hour
- Lambda Labs: ~$0.60/hour

**48 satellites, 5 hours = $3-6 total!**

### Tips to Save Money
1. Use preemptible/spot instances (50-80% cheaper)
2. Stop instance when not training
3. Download checkpoints and delete instance
4. Use smaller satellite count (24 = 2 hours = $1.20-2.40)

---

**Ready to launch! 🚀**
