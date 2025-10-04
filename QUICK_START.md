# 🚀 Quick Start Guide - AstroML

## 🎯 What Can I Do?

### 1️⃣ Train Satellites
```bash
python3 train.py --algorithm ppo --satellites 12 --episodes 2000
```
- Auto-enables beautiful CLI dashboard
- Web dashboard available at `http://localhost:8000`
- Checkpoints saved every 500 episodes

### 2️⃣ Visualize Training (Live)
While training is running, open another terminal:
```bash
python3 demo_realtime_viz.py
```
Open `http://localhost:8001` to see real-time 3D visualization.

### 3️⃣ Visualize Trained Checkpoints ⭐ NEW!
After training completes:
```bash
# List all saved checkpoints
python3 visualize_checkpoint.py --list

# Visualize a specific checkpoint
python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep2000.pt

# Run multiple episodes
python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep2000.pt --episodes 5
```

## 📊 Available Tools

| Tool | Purpose | Port | Command |
|------|---------|------|---------|
| **Training Dashboard** | Monitor training progress | 5000 | Auto-enabled in `train.py` |
| **Live Demo** | See satellites in action | 5001 | `python3 demo_realtime_viz.py` |
| **Checkpoint Viewer** | Review trained models | 5001 | `python3 visualize_checkpoint.py --checkpoint <file>` |

## 🎨 Visualization Features

### Real-time 3D View
- 🌍 Realistic Earth with Blue Marble textures
- 🛰️ Detailed satellite models with rotating solar panels
- 📡 Communication links between satellites
- 🎯 Ground targets (green = covered, orange = uncovered)
- ✨ Smooth 20-30 FPS real-time updates
- 🎮 Interactive camera controls (zoom, rotate, pan)

### Training Dashboard
- 📈 Live training charts (reward, coverage over time)
- 📊 Beautiful CLI with colors and progress bars
- 🏆 Status badges (🌟 Excellent, ✨ Great, etc.)
- ⏱️ ETA estimation
- 💾 Checkpoint tracking

## 🔧 Common Workflows

### Workflow 1: Train and Monitor
```bash
# Terminal 1: Start training
python3 train.py --algorithm ppo --satellites 12 --episodes 2000

# Terminal 2: Watch live 3D visualization
python3 demo_realtime_viz.py

# Browser 1: Training metrics at http://localhost:8000
# Browser 2: Live 3D at http://localhost:8001
```

### Workflow 2: Review Past Training
```bash
# List checkpoints
python3 visualize_checkpoint.py --list

# Visualize best checkpoint
python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep2000.pt --episodes 10

# Open: http://localhost:8001
```

### Workflow 3: Compare Checkpoints
```bash
# Visualize early checkpoint
python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep500.pt --port 8001

# In another terminal, visualize late checkpoint
python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep2000.pt --port 5002

# Compare behavior side-by-side in two browser tabs!
```

## 📝 Arguments Cheat Sheet

### Training (`train.py`)
```bash
--algorithm ppo|dqn       # RL algorithm (default: ppo)
--satellites 12           # Number of satellites
--episodes 2000           # Training episodes
--checkpoint-dir path     # Where to save checkpoints
--eval-interval 100       # Evaluate every N episodes
--save-interval 500       # Save checkpoint every N episodes
```

### Checkpoint Visualization (`visualize_checkpoint.py`)
```bash
--list                    # List available checkpoints
--checkpoint path         # Path to checkpoint file
--episodes 5              # Number of episodes to run (default: 1)
--steps 1000             # Steps per episode (default: 500)
--port 8001              # Visualization port (default: 5001)
--fps 30                 # Frame rate (default: 20)
```

## 🐛 Troubleshooting

### Port Already in Use
```bash
# Change port for checkpoint viewer
python3 visualize_checkpoint.py --checkpoint <file> --port 5002

# Change port for demo
# Edit demo_realtime_viz.py line: renderer = create_realtime_renderer(port=5002)
```

### No Checkpoints Found
```bash
# Make sure you trained with checkpoint saving enabled
python3 train.py --satellites 12 --episodes 2000 --checkpoint-dir checkpoints

# Checkpoints are saved every 500 episodes by default
```

### Coverage Still Zero
- **Normal!** Coverage requires 500-2000 episodes to learn
- Early episodes focus on learning orbit mechanics
- Coverage improves around episode 200-500
- Peak coverage achieved around episode 1000-1500

### Visualization Not Updating
1. Check that server started: "Renderer started on port 8001"
2. Verify browser opened: `http://localhost:8001`
3. Check browser console for errors (F12)
4. Try refreshing the page

## 💡 Pro Tips

1. **Run multiple episodes** when visualizing checkpoints to see variety:
   ```bash
   python3 visualize_checkpoint.py --checkpoint <file> --episodes 10
   ```

2. **Compare training stages** by visualizing different checkpoints:
   - Early (ep 500): Learning basic orbits
   - Middle (ep 1000): Discovering coverage
   - Late (ep 2000): Optimized behavior

3. **Monitor training remotely**: The web dashboard works on your local network!
   ```bash
   # On server: Get IP address
   ifconfig | grep "inet "
   
   # On laptop: Open http://<server-ip>:5000
   ```

4. **Save interesting episodes**: Take screenshots during visualization for documentation

5. **Check coverage trends**: Watch the "Coverage %" in the live stats panel

## 📚 Documentation

- `REALTIME_VIZ_GUIDE.md` - Complete visualization guide
- `DASHBOARD_GUIDE.md` - Training dashboard usage
- `COVERAGE_ISSUE_RESOLVED.md` - Why coverage was zero (fixed!)
- `WHY_COVERAGE_ZERO.md` - Quick reference

## 🎉 Example Session

```bash
# 1. Train satellites
$ python3 train.py --algorithm ppo --satellites 12 --episodes 2000

# ... training runs for ~1 hour ...
# Checkpoints saved: ep500, ep1000, ep1500, ep2000

# 2. List checkpoints
$ python3 visualize_checkpoint.py --list

📦 Available Checkpoints (4 found)
┌────┬───────────────────────────┬──────────┬──────────────────┐
│ #  │ Filename                  │ Size     │ Modified         │
├────┼───────────────────────────┼──────────┼──────────────────┤
│ 1  │ ppo_12sats_ep500.pt      │ 2.34 MB  │ 2025-10-04 14:30 │
│ 2  │ ppo_12sats_ep1000.pt     │ 2.34 MB  │ 2025-10-04 15:00 │
│ 3  │ ppo_12sats_ep1500.pt     │ 2.34 MB  │ 2025-10-04 15:30 │
│ 4  │ ppo_12sats_ep2000.pt     │ 2.34 MB  │ 2025-10-04 16:00 │
└────┴───────────────────────────┴──────────┴──────────────────┘

# 3. Visualize best checkpoint
$ python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep2000.pt --episodes 5

╔══════════════════════════════════════════════════════════════════╗
║        🛰️  CHECKPOINT VISUALIZATION TOOL  🛰️                    ║
╚══════════════════════════════════════════════════════════════════╝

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

# ... Watch 5 episodes in beautiful 3D! ...
```

## 🎓 Next Steps

1. **Train your first model**: Start with 12 satellites, 2000 episodes
2. **Watch it learn**: Use the checkpoint viewer to see improvement
3. **Experiment**: Try different algorithms, satellite counts, rewards
4. **Optimize**: Adjust hyperparameters based on training metrics
5. **Deploy**: Use trained models for real constellation planning!

---

**Happy training! 🚀✨**

For detailed guides, see the documentation files in this directory.
