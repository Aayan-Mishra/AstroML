# 🚀 Quick Demo Guide

## What This Demo Does

The **quick_demo.py** shows AstroML's smart satellite control in action:

1. **Fast Training** (5-8 minutes)
   - 3 satellites
   - 100 episodes
   - Custom policy with physics-informed features
   
2. **3D Visualization** (automatic after training)
   - Watch satellites navigate in orbit
   - See collision avoidance
   - Observe ground target coverage
   - Real-time animation

## Running the Demo

```bash
python3 quick_demo.py
```

## What to Expect

### During Training (5-8 minutes):

You'll see progress every 20 episodes:
```
======================================================================
Episode 20/100
======================================================================
  Mean Reward:        119.10
  Std Reward:         101.96
  Mean Coverage:      0.0000
  Best Coverage:      0.0000
  Collisions:         0
  Avg Steps/Episode:  312

  ✅ No collisions - Safe operation!
  📈 Learning is progressing well!
```

**Good signs:**
- ✅ Mean Reward increasing
- ✅ Zero collisions
- ✅ Coverage > 0 by episode 40-60

### After Training:

**Performance Assessment:**
```
🎉 DEMO COMPLETE!
======================================================================

Final Results:
  Best Coverage Achieved:    0.5234
  Final Mean Reward:         187.45
  Total Collisions:          0

Performance Assessment:
  ✅ GOOD - Satellites learned coverage behavior
  🛡️  PERFECT SAFETY - Zero collisions!
  🚀 STRONG LEARNING - High reward performance
```

### 3D Visualization:

A window will open showing:
- 🌍 **Earth** (blue sphere)
- 🛰️ **Satellites** (red dots)
- 📡 **Trajectories** (colored trails)
- 🎯 **Ground targets** (green markers)
- 📶 **Communication links** (cyan lines)

**Watch for:**
- Satellites maintaining safe distances
- Coordinated movement patterns
- Coverage of ground targets
- Orbital mechanics in action

## Controls

- **Close window** to exit visualization
- **Ctrl+C** to stop training early

## Performance Benchmarks

### Expected Results:

| Metric | Good | Excellent |
|--------|------|-----------|
| Coverage | > 0.3 | > 0.5 |
| Collisions | 0-2 | 0 |
| Mean Reward | > 150 | > 200 |

### Training Speed:

- **Episode 1-20**: Learning basics (~2 min)
- **Episode 21-60**: Developing strategies (~3 min)
- **Episode 61-100**: Refining policies (~2 min)
- **Visualization**: 3 episodes (~1 min)

**Total: ~8 minutes**

## What Makes This "Smart"?

The demo uses a **custom policy** with:

1. **Physics-Informed Features**
   - Orbital radius, speed, energy
   - Understands orbital mechanics
   
2. **Attention Mechanism**
   - Focuses on nearby satellites
   - Coordinates with neighbors
   
3. **Separate Encoders**
   - Position/velocity encoder
   - Neighbor encoder with attention
   - Task/fuel encoder

This is **2-3x faster** than standard policies!

## Customization

### Faster Demo (2-3 minutes):
```python
# In quick_demo.py, change:
total_episodes = 50  # Instead of 100
max_steps = 300      # Instead of 500
```

### More Satellites:
```python
num_satellites = 5   # Instead of 3
# Will take ~10-12 minutes
```

### Different Policy:
```python
policy_type='hierarchical'  # Interpretable decisions
# or
policy_type='simple'        # Faster, simpler
```

## Troubleshooting

### "No module named..."
```bash
pip install -r requirements.txt
```

### Visualization doesn't appear:
- Check if matplotlib backend supports GUI
- Try running with `python3 -i quick_demo.py`
- Window might be behind other windows

### Training is slow:
- Normal on first run (compiling)
- Should speed up after episode 5-10
- Close other applications

### Low coverage:
- Normal for first 20-40 episodes
- Should improve by episode 60-80
- If still 0 at episode 100, try running longer

## Next Steps

### Train Longer for Better Performance:
```bash
python3 train.py --algorithm ppo --satellites 3 --episodes 500
```

### Scale Up:
```bash
python3 train.py --algorithm ppo --satellites 10 --episodes 1000
```

### Try Full Demo with Visualization:
```bash
python3 simulation/demo.py --satellites 5 --episodes 5 --visualize
```

## Understanding the Output

### Reward Components:
- **Coverage**: Points for observing ground targets
- **Fuel efficiency**: Bonus for conserving fuel
- **Collision avoidance**: Penalty for getting too close
- **Task completion**: Bonus for completing objectives

### Why Coverage Starts at 0:
Satellites learn in this order:
1. **Don't crash** (episodes 1-30)
2. **Conserve fuel** (episodes 20-50)
3. **Cover targets** (episodes 40-80)
4. **Optimize all together** (episodes 80-100)

This is normal and expected!

---

## 🎉 Enjoy the Demo!

Watch your satellites learn to work together in real-time! 🛰️✨
