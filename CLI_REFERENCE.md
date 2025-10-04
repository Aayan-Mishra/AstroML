# 🛠️ CLI Tools Reference - AstroML

Complete reference for all command-line tools in AstroML.

---

## 📋 Table of Contents

1. [Training Tools](#training-tools)
2. [Visualization Tools](#visualization-tools)
3. [Analysis Tools](#analysis-tools)
4. [Utility Tools](#utility-tools)

---

## Training Tools

### `train.py` - Train Satellite Constellations

**Purpose:** Train multi-agent reinforcement learning models for satellite constellations.

**Features:**
- ✅ Auto-enables beautiful CLI dashboard
- ✅ Web dashboard on port 8000
- ✅ Automatic checkpoint saving
- ✅ Live training metrics
- ✅ Evaluation intervals
- ✅ Multi-algorithm support (PPO, DQN)

**Usage:**
```bash
python3 train.py [OPTIONS]
```

**Arguments:**
| Argument | Type | Default | Description |
|----------|------|---------|-------------|
| `--algorithm` | str | `ppo` | Algorithm: `ppo` or `dqn` |
| `--satellites` | int | `6` | Number of satellites in constellation |
| `--episodes` | int | `1000` | Total training episodes |
| `--max-steps` | int | `500` | Steps per episode |
| `--hidden-dim` | int | `256` | Hidden layer dimension |
| `--num-heads` | int | `4` | Attention heads (PPO only) |
| `--lr` | float | `3e-4` | Learning rate |
| `--gamma` | float | `0.99` | Discount factor |
| `--batch-size` | int | `64` | Training batch size |
| `--checkpoint-dir` | str | `checkpoints` | Checkpoint save directory |
| `--save-interval` | int | `500` | Save checkpoint every N episodes |
| `--eval-interval` | int | `100` | Evaluate every N episodes |
| `--seed` | int | `42` | Random seed |

**Examples:**

```bash
# Basic training (6 satellites, PPO, 1000 episodes)
python3 train.py

# Production training (12 satellites, 2000 episodes)
python3 train.py --algorithm ppo --satellites 12 --episodes 2000

# DQN training with custom learning rate
python3 train.py --algorithm dqn --satellites 8 --lr 1e-4

# Long training with frequent checkpoints
python3 train.py --satellites 12 --episodes 5000 --save-interval 250

# Custom network architecture
python3 train.py --hidden-dim 512 --num-heads 8
```

**Output:**
```
╔══════════════════════════════════════════════════════════════════╗
║                    🛰️  ASTROML TRAINING  🛰️                     ║
╚══════════════════════════════════════════════════════════════════╝

🚀 Training Configuration
┌─────────────────────┬───────────┐
│ Algorithm           │ PPO       │
│ Satellites          │ 12        │
│ Episodes            │ 2000      │
│ Steps per Episode   │ 500       │
└─────────────────────┴───────────┘

🌐 Web Dashboard: http://localhost:8000

Episode  100/2000 | Reward: -15.43 | Coverage: 12.5% | Status: 💫 Good
Episode  200/2000 | Reward:  -8.21 | Coverage: 28.3% | Status: ✨ Great
...
```

---

## Visualization Tools

### `visualize_checkpoint.py` - Review Trained Models ⭐ NEW!

**Purpose:** Visualize trained satellite constellations from saved checkpoints.

**Features:**
- ✅ List all available checkpoints
- ✅ Load and display checkpoint metadata
- ✅ Real-time 3D visualization of trained behavior
- ✅ Run multiple episodes
- ✅ Beautiful Rich CLI interface
- ✅ Live statistics during playback

**Usage:**
```bash
python3 visualize_checkpoint.py [OPTIONS]
```

**Arguments:**
| Argument | Type | Default | Description |
|----------|------|---------|-------------|
| `--checkpoint`, `-c` | str | - | Path to checkpoint file (.pt) |
| `--list`, `-l` | flag | - | List all available checkpoints |
| `--episodes`, `-e` | int | `1` | Number of episodes to visualize |
| `--steps`, `-s` | int | `500` | Maximum steps per episode |
| `--port`, `-p` | int | `5001` | Visualization server port |
| `--fps` | int | `20` | Frames per second |
| `--checkpoint-dir` | str | `checkpoints` | Checkpoint directory |

**Examples:**

```bash
# List available checkpoints
python3 visualize_checkpoint.py --list

# Visualize a specific checkpoint (1 episode)
python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep1000.pt

# Run 5 episodes to see variety
python3 visualize_checkpoint.py -c checkpoints/ppo_12sats_ep2000.pt -e 5

# Long episode with custom port
python3 visualize_checkpoint.py \
  --checkpoint checkpoints/ppo_12sats_ep1500.pt \
  --episodes 3 \
  --steps 1000 \
  --port 5002

# High frame rate for smooth playback
python3 visualize_checkpoint.py -c checkpoints/ppo_12sats_ep2000.pt --fps 30
```

**Output:**
```
╔══════════════════════════════════════════════════════════════════╗
║        🛰️  CHECKPOINT VISUALIZATION TOOL  🛰️                    ║
╚══════════════════════════════════════════════════════════════════╝

📁 Scanning checkpoint directory: checkpoints

📦 Available Checkpoints (4 found)
┌────┬───────────────────────────┬──────────┬──────────────────┐
│ #  │ Filename                  │ Size     │ Modified         │
├────┼───────────────────────────┼──────────┼──────────────────┤
│ 1  │ ppo_12sats_ep500.pt      │ 2.34 MB  │ 2025-10-04 14:30 │
│ 2  │ ppo_12sats_ep1000.pt     │ 2.34 MB  │ 2025-10-04 15:00 │
│ 3  │ ppo_12sats_ep1500.pt     │ 2.34 MB  │ 2025-10-04 15:30 │
│ 4  │ ppo_12sats_ep2000.pt     │ 2.34 MB  │ 2025-10-04 16:00 │
└────┴───────────────────────────┴──────────┴──────────────────┘

📥 Loading checkpoint: checkpoints/ppo_12sats_ep2000.pt
✅ Checkpoint loaded successfully!

╭─────────────── Checkpoint Info ───────────────╮
│  Episode        2000                          │
│  Algorithm      PPO                           │
│  Satellites     12                            │
│  Reward         -0.85                         │
│  Coverage       72.5%                         │
╰───────────────────────────────────────────────╯

🌐 Visualization Ready!
Open in your browser: http://localhost:8001

🎬 Episode 1
────────────────────────────────────────────────────────────────
  Step   50 | Reward:   -0.92 | Coverage:  68.5% | Covered: 14/20
  Step  100 | Reward:   -0.88 | Coverage:  71.0% | Covered: 15/20
  ...
```

---

### `demo_realtime_viz.py` - Live 3D Demo

**Purpose:** Demo script showing real-time 3D visualization with random satellite behavior.

**Features:**
- ✅ 6-satellite constellation
- ✅ Real-time 3D Earth with textures
- ✅ Satellite models with solar panels
- ✅ Coverage tracking
- ✅ Communication links
- ✅ ~20 FPS smooth animation

**Usage:**
```bash
python3 demo_realtime_viz.py
```

**No arguments** - Just run it and open `http://localhost:8001`

**Output:**
```
======================================================================
🌍 Real-time 3D Satellite Visualization
======================================================================

📡 Initializing satellite constellation...
🎨 Starting real-time renderer...

======================================================================
✅ Visualization Ready!
======================================================================

🌐 Open in your browser:
   http://localhost:8001

Step    0 | Coverage:  15.0% | Covered: 3/20 | Links: 8
Step   50 | Coverage:  20.0% | Covered: 4/20 | Links: 10
...
```

---

## Analysis Tools

### `debug_coverage.py` - Test Coverage System

**Purpose:** Verify that coverage tracking is working correctly.

**Features:**
- ✅ Tests visibility calculations
- ✅ Validates coverage percentage
- ✅ Generates diagnostic output
- ✅ Creates test visualization

**Usage:**
```bash
python3 debug_coverage.py
```

**Output:**
```
Testing coverage system...

Initial state:
- Satellites: 6
- Ground targets: 20
- Coverage: 0.0%

After 100 steps:
- Coverage achieved: 15.0%
- Targets covered: 3/20
- Visibility checks passed: ✅

Coverage system working correctly!
```

---

## Utility Tools

### Environment Testing

**Test environment setup:**
```bash
python3 -c "from simulation.environment import SatelliteEnvironment; env = SatelliteEnvironment(); print('✅ Environment OK')"
```

**Test renderer:**
```bash
python3 -c "from simulation.realtime_renderer import create_realtime_renderer; print('✅ Renderer OK')"
```

**Check dependencies:**
```bash
python3 -c "import torch, numpy, rich, flask; print('✅ All dependencies installed')"
```

---

## Common Workflows

### Workflow 1: Train → Visualize
```bash
# Step 1: Train model
python3 train.py --satellites 12 --episodes 2000

# Step 2: List checkpoints
python3 visualize_checkpoint.py --list

# Step 3: Visualize best checkpoint
python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep2000.pt --episodes 5
```

### Workflow 2: Monitor Training Live
```bash
# Terminal 1: Start training
python3 train.py --satellites 12 --episodes 2000

# Terminal 2: Live demo (optional, for fun)
python3 demo_realtime_viz.py

# Browser 1: Training dashboard → http://localhost:8000
# Browser 2: Live 3D demo → http://localhost:8001
```

### Workflow 3: Compare Checkpoints
```bash
# Terminal 1: Early checkpoint
python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep500.pt --port 8001

# Terminal 2: Late checkpoint
python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep2000.pt --port 5002

# Browser 1: http://localhost:8001 (untrained behavior)
# Browser 2: http://localhost:5002 (trained behavior)
# Compare side-by-side!
```

---

## Port Reference

| Port | Tool | Purpose |
|------|------|---------|
| 5000 | Training Dashboard | Live training metrics |
| 5001 | Visualization Server | Real-time 3D viewer |
| 5002+ | Custom | Use `--port` for additional instances |

---

## Environment Variables

Currently no environment variables are used. All configuration via CLI arguments.

---

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Error (file not found, invalid arguments, etc.) |
| 2 | Keyboard interrupt (Ctrl+C) |

---

## Tips & Tricks

### 1. Run Multiple Visualizations
```bash
# Watch two checkpoints simultaneously
python3 visualize_checkpoint.py -c checkpoints/ep1000.pt --port 8001 &
python3 visualize_checkpoint.py -c checkpoints/ep2000.pt --port 5002 &
```

### 2. Background Training
```bash
# Train in background, log to file
nohup python3 train.py --satellites 12 --episodes 5000 > training.log 2>&1 &

# Check progress
tail -f training.log
```

### 3. Quick Health Check
```bash
# Verify all systems working
python3 debug_coverage.py && echo "✅ Coverage OK" && \
python3 -c "from simulation.realtime_renderer import create_realtime_renderer; print('✅ Renderer OK')" && \
python3 visualize_checkpoint.py --list
```

### 4. Custom Checkpoint Names
```bash
# When training, rename checkpoint directory for organization
python3 train.py --checkpoint-dir experiments/run_001
python3 train.py --checkpoint-dir experiments/run_002_high_lr

# Later, visualize specific experiment
python3 visualize_checkpoint.py --checkpoint experiments/run_001/ppo_12sats_ep2000.pt
```

---

## Getting Help

### Command-specific help:
```bash
python3 train.py --help
python3 visualize_checkpoint.py --help
```

### Documentation:
- `QUICK_START.md` - Quick start guide
- `REALTIME_VIZ_GUIDE.md` - Visualization details
- `DASHBOARD_GUIDE.md` - Dashboard usage
- `README.md` - Project overview

### Report Issues:
- Check documentation first
- Verify dependencies installed
- Check port conflicts
- Review error messages carefully

---

**Last Updated:** October 4, 2025

**Version:** 2.0.0 (With real-time visualization & checkpoint viewer!)
