# 🔌 Port Reference - AstroML

## Active Ports

| Port | Service | Purpose | URL |
|------|---------|---------|-----|
| **8000** | Training Dashboard | Live training metrics & charts | `http://localhost:8000` |
| **8001** | 3D Visualization | Real-time satellite viewer | `http://localhost:8001` |
| **8002+** | Additional Viewers | Compare multiple checkpoints | `http://localhost:8002` |

## Why Port 8000/8001?

Ports 5000 and 5001 can have issues on some systems:
- macOS AirPlay Receiver uses port 5000
- Some system services block ports below 8000
- **Ports 8000+ are generally safer and more reliable**

## Usage Examples

### Training Dashboard (Auto-starts)
```bash
python3 train.py --satellites 12 --episodes 2000
# Dashboard automatically opens on http://localhost:8000
```

### Visualize Checkpoint
```bash
python3 visualize_checkpoint.py --checkpoint checkpoints/best_agent_0_ppo_6sats.pth
# Opens on http://localhost:8001
```

### Custom Port
```bash
python3 visualize_checkpoint.py --checkpoint checkpoints/best_agent_0_ppo_6sats.pth --port 8002
# Opens on http://localhost:8002
```

### Demo Visualization
```bash
python3 demo_realtime_viz.py
# Opens on http://localhost:8001
```

## Compare Multiple Checkpoints

Run multiple visualizations simultaneously on different ports:

```bash
# Terminal 1: Early checkpoint
python3 visualize_checkpoint.py --checkpoint checkpoints/ep500.pth --port 8001

# Terminal 2: Late checkpoint
python3 visualize_checkpoint.py --checkpoint checkpoints/ep1000.pth --port 8002

# Browser: Open both URLs side-by-side!
# http://localhost:8001  vs  http://localhost:8002
```

## Troubleshooting

### Port Already in Use
```bash
# Error: Address already in use
# Solution: Use a different port
python3 visualize_checkpoint.py --checkpoint <file> --port 8003
```

### Can't Connect to Dashboard
1. Check if server started: Look for "Running on http://localhost:8000"
2. Try refreshing the browser
3. Check firewall settings
4. Try a different port: `--port 8005`

### macOS AirPlay Blocking Port 5000
If you previously had issues with port 5000, this is now fixed!
All tools use port 8000/8001 by default.

To disable AirPlay Receiver on macOS (if still needed):
1. System Settings → General → AirDrop & Handoff
2. Turn off "AirPlay Receiver"

## Port Summary

**Default Ports (New):**
- Training Dashboard: **8000** ✅
- Visualization: **8001** ✅

**Old Ports (Deprecated):**
- ~~5000~~ → 8000
- ~~5001~~ → 8001

All documentation and code updated to use the new ports!

---

**Last Updated:** October 4, 2025
