# 🎨 Beautiful Training Dashboard

## Installation

Install the required dependencies:

```bash
pip install -r requirements_dashboard.txt
```

Or install individually:

```bash
pip install rich flask flask-cors
```

## Features

### ✨ Beautiful CLI Interface

The new CLI provides:
- **ASCII Art Header** - Stunning AstroML logo
- **Real-time Metrics Table** - Live updating progress
- **Color-coded Status** - Visual indicators for performance
- **Progress Bars** - Visual training progress
- **Emoji Indicators** - Fun and informative status symbols
- **Clean Layout** - Easy to read, organized display

**Metrics Shown:**
- Episode progress with percentage bar
- Episode and mean rewards with trend indicators
- Coverage percentage with status badges
- Collision counts with safety status
- Training speed (episodes/sec)
- ETA (estimated time remaining)

### 🌐 Web Dashboard

Real-time web interface with:
- **Live Metrics** - Auto-updating every 2 seconds
- **Interactive Charts** - Reward and coverage over time
- **Beautiful Design** - Gradient backgrounds, glass morphism
- **Responsive Layout** - Works on any screen size
- **Status Badges** - Color-coded performance indicators

**Access at:** `http://localhost:8000`

## Usage

### Basic Training

The dashboard activates automatically when you run training:

```bash
python3 train.py \
  --algorithm ppo \
  --satellites 12 \
  --episodes 2000 \
  --checkpoint-dir checkpoints
```

**Output:**
```
╔═══════════════════════════════════════════════════════════════════════╗
║                                                                       ║
║     █████╗ ███████╗████████╗██████╗  ██████╗ ███╗   ███╗██╗         ║
║    ██╔══██╗██╔════╝╚══██╔══╝██╔══██╗██╔═══██╗████╗ ████║██║         ║
║    ███████║███████╗   ██║   ██████╔╝██║   ██║██╔████╔██║██║         ║
║    ██╔══██║╚════██║   ██║   ██╔══██╗██║   ██║██║╚██╔╝██║██║         ║
║    ██║  ██║███████║   ██║   ██║  ██║╚██████╔╝██║ ╚═╝ ██║███████╗    ║
║    ╚═╝  ╚═╝╚══════╝   ╚═╝   ╚═╝  ╚═╝ ╚═════╝ ╚═╝     ╚═╝╚══════╝    ║
║                                                                       ║
╚═══════════════════════════════════════════════════════════════════════╝

🌐 Web Dashboard: http://localhost:8000
```

### Web Dashboard Features

#### Metric Cards
- **Episode Progress** - Current episode and percentage complete
- **Mean Reward** - 100-episode average with trend
- **Coverage** - Percentage with status badge
- **Collisions** - Count with safety indicator
- **Speed** - Episodes per second
- **ETA** - Time remaining in minutes

#### Live Charts
- **Reward Progress** - Line chart showing reward trend
- **Coverage Progress** - Line chart showing coverage improvement

#### Status Badges
- 🌟 **Excellent** - Coverage ≥ 70%
- ✨ **Great** - Coverage ≥ 50%
- 💫 **Good** - Coverage ≥ 30%
- 🌙 **Learning** - Coverage ≥ 10%
- 🌑 **Exploring** - Coverage < 10%

### Evaluation Reports

Every 100 episodes (by default), you'll see:

```
┌─────────────────────── 📊 Evaluation Results ───────────────────────┐
│                                                                      │
│ Episode 800 Evaluation                                               │
│                                                                      │
│ Performance:                                                         │
│   • Mean Reward: -1.09 ± 0.07                                       │
│   • Mean Coverage: 65.3%                                             │
│   • Max Coverage: 72.1%                                              │
│                                                                      │
│ Safety:                                                              │
│   • Collisions: 0                                                    │
│   • Safety Overrides: 12                                             │
│                                                                      │
│ Training:                                                            │
│   • Episodes Completed: 800 / 2000                                   │
│   • Speed: 2.45 ep/s                                                 │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

### Checkpoint Notifications

```
┌────────────────────── Checkpoint ───────────────────────┐
│                                                          │
│ 💾 Checkpoint saved at episode 500                       │
│    → checkpoints/checkpoint_ep500_ppo_12sats_20251004   │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

### Completion Summary

```
┌────────────────────── 🎊 Training Complete ──────────────────────┐
│                                                                   │
│ Training Complete! 🎉                                             │
│                                                                   │
│ Final Results:                                                    │
│   • Total Episodes: 2000                                          │
│   • Best Reward: -0.85                                            │
│   • Final Coverage: 68.5%                                         │
│   • Total Time: 45.3 minutes                                      │
│   • Average Speed: 2.38 ep/s                                      │
│                                                                   │
│ Achievements:                                                     │
│   ✅ Zero Collisions!                                             │
│   🌟 Excellent Coverage!                                          │
│   🏆 Stable Training!                                             │
│                                                                   │
└───────────────────────────────────────────────────────────────────┘
```

## Customization

### Change Web Port

```bash
# Dashboard runs on port 8000 by default
# To change, edit train.py:
dashboard = TrainingDashboard(
    total_episodes=total_episodes,
    num_satellites=num_satellites,
    algorithm=algorithm,
    web_port=8080  # Change to your preferred port
)
```

### Disable Features

If you don't want the web dashboard or rich CLI:

```python
# The dashboard gracefully degrades if dependencies aren't installed
# Just don't install the requirements and it will use plain text output
```

## Troubleshooting

### Port Already in Use

If port 8000 is taken:
```
Error: Address already in use
```

**Solution:** Change the port in `train.py` or kill the process using port 8000:
```bash
lsof -ti:5000 | xargs kill -9
```

### Rich Not Displaying Properly

If you see weird characters instead of beautiful formatting:

**Solution:** Update your terminal:
- Use modern terminals like iTerm2, Windows Terminal, or VS Code terminal
- Update to latest version
- Enable UTF-8 encoding

### Web Dashboard Not Loading

**Check:**
1. Server started? Look for: `🌐 Web Dashboard: http://localhost:8000`
2. Firewall blocking port?
3. Try accessing from: `http://127.0.0.1:5000`

## Screenshots

### CLI View
```
┌────────────────────────────────────────────────────────────────┐
│ Metric              │ Value              │ Status              │
├────────────────────────────────────────────────────────────────┤
│ Progress            │ 800/2000           │ ████████████░░░░░░  │
│ Episode Reward      │ -1.15              │ → Steady            │
│ Mean Reward (100ep) │ -1.09              │ Best: -0.85 🏆      │
│ Coverage            │ 65.3%              │ 🌟 Excellent!       │
│ Collisions          │ 0                  │ ✅ Perfect!         │
│ Speed               │ 2.45 ep/s          │ ⚡                  │
│ ETA                 │ 8.2 minutes        │ ⏱️                  │
└────────────────────────────────────────────────────────────────┘
```

### Web View
```
+------------------------------------------------------------------+
|                    🛰️ AstroML Training                          |
|           Real-time Multi-Agent Satellite Training              |
+------------------------------------------------------------------+
|                                                                  |
|  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            |
|  │  Episode    │  │ Mean Reward │  │  Coverage   │            |
|  │    800      │  │    -1.09    │  │   65.3%     │            |
|  │   40% ████  │  │  ↗️ Improving│  │  ✨ Great!  │            |
|  └─────────────┘  └─────────────┘  └─────────────┘            |
|                                                                  |
|  ┌──────────────── 📈 Reward Progress ─────────────────┐       |
|  │                        📊                            │       |
|  └──────────────────────────────────────────────────────┘       |
|                                                                  |
|  ┌──────────────── 🎯 Coverage Progress ───────────────┐       |
|  │                        📈                            │       |
|  └──────────────────────────────────────────────────────┘       |
+------------------------------------------------------------------+
```

## Tips

1. **Keep Web Dashboard Open** - Monitor training from any device on your network
2. **Watch for Status Changes** - Badges change color as performance improves
3. **Track Trends** - Charts show if training is improving or stuck
4. **Monitor ETA** - Plan your breaks based on remaining time
5. **Check Safety** - Zero collisions = good safety learning

## Future Enhancements

Coming soon:
- 📊 Real-time 3D satellite visualization
- 📈 More detailed performance charts
- 💾 Download training logs as CSV
- 🎬 Replay training episodes
- 🔔 Notification when training completes
- 📱 Mobile-responsive design improvements

Enjoy your beautiful training experience! 🚀✨
