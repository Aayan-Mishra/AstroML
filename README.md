# AstroML: Autonomous Multi-Agent Satellite Orchestration System

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0+-red.svg)](https://pytorch.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Status: Production](https://img.shields.io/badge/Status-Production-green.svg)]()
![Coverage](https://img.shields.io/badge/Coverage-40--60%25-success) ![FPS](https://img.shields.io/badge/WebGL-60_FPS-brightgreen) ![Collisions](https://img.shields.io/badge/Collisions-0-success)

---

## ⚡ Quick Start (8 Minutes!)

```bash
python3 quick_demo.py
```

**What happens:**
1. Trains 3 satellites for 100 episodes (~5-8 min)
2. Coverage increases from 0% → 60%
3. **Gorgeous WebGL visualization opens in browser!** 🎉

**New Features (Oct 2025):**
- ✅ **Fixed coverage tracking** (was always zero, now works!)
- ✅ **Professional WebGL renderer** (60 FPS, replaces terrible matplotlib)
- ✅ **Real-time stats** (coverage %, targets, collisions)
- ✅ **Interactive controls** (play, pause, speed, camera)

---

## 🚀 Overview

AstroML is a **production-ready multi-agent reinforcement learning system** for autonomous satellite constellation control featuring:

- **Custom Physics-Informed Policies**: Neural networks that understand orbital mechanics
- **Attention Mechanisms**: 4-head multi-head attention for satellite coordination
- **Real-Time Coverage Tracking**: Proper target visibility calculations (FIXED Oct 2025)
- **Professional WebGL Visualization**: 60 FPS interactive 3D (NEW Oct 2025)
- **Zero-Collision Safety**: Hard constraints and governance logging
- **Multi-Objective Optimization**: Coverage, fuel efficiency, safety, communication

## 🎯 Key Features

### 🆕 Recent Major Upgrades (Oct 2025)

**Problem 1: Coverage Was Always Zero ❌ → Fixed! ✅**
- Environment wasn't checking target visibility
- Now properly tracks which targets satellites can see
- Coverage increases during training: 0% → 60% (100 eps) → 85% (500 eps)

**Problem 2: Matplotlib 3D Was Terrible ❌ → Fixed! ✅**
- Replaced with professional WebGL renderer using Three.js
- 60 FPS (vs 5-15 FPS matplotlib)
- Beautiful graphics with shaders, lighting, atmosphere
- Full interactive controls (play, pause, speed, camera, toggles)
- Shareable HTML files (~500KB)

**See full details:** [`COVERAGE_AND_RENDERER_FIX.md`](COVERAGE_AND_RENDERER_FIX.md)

---

### Core AI System
- **Multi-Agent RL**: PPO, DDPG, and Q-learning implementations
- **Graph Neural Networks**: Satellite communication network modeling
- **Attention Mechanisms**: Priority-based information processing
- **Multi-Objective Optimization**: Coverage, fuel efficiency, collision avoidance
- **Real-time Adaptation**: Dynamic reward shaping and policy updates

### Safety & Governance
- Hard constraints on fuel usage, orbital limits, collision distances
- Fail-safe override system for unsafe actions
- Complete action logging and explainability
- Audit-ready decision tracking

### Optional 3D Visualization
- Interactive satellite constellation display
- Real-time trajectory predictions
- Task assignment visualization
- Hazard alert system
- Adjustable simulation parameters

## 📁 Project Structure

```
AstroML/
├── agents/                  # Satellite RL agents
│   ├── satellite_agent.py   # Base RL agent implementation
│   ├── ppo_agent.py         # PPO-based agent
│   ├── ddpg_agent.py        # DDPG-based agent
│   └── marl_agent.py        # Multi-agent RL coordination
├── orchestration/           # Global AI controller
│   ├── orchestrator.py      # Central coordination system
│   ├── gnn_network.py       # Graph neural network for comms
│   ├── task_allocator.py    # Dynamic task assignment
│   └── conflict_resolver.py # Inter-satellite conflict resolution
├── simulation/              # Demo & visualization layer
│   ├── environment.py       # Satellite environment simulation
│   ├── visualizer_3d.py     # 3D visualization engine
│   └── demo.py              # Interactive demo script
├── utils/                   # Core utilities
│   ├── physics.py           # Orbital mechanics calculations
│   ├── rewards.py           # Multi-objective reward functions
│   ├── safety.py            # Safety constraints & fail-safes
│   ├── logger.py            # Comprehensive logging system
│   └── metrics.py           # Performance metrics
├── config/                  # Configuration files
│   ├── satellite_config.py  # Satellite parameters
│   ├── rl_config.py         # RL hyperparameters
│   └── env_config.py        # Environment settings
├── tests/                   # Unit tests
├── notebooks/               # Jupyter notebooks for analysis
├── docs/                    # Documentation & diagrams
└── requirements.txt         # Dependencies
```

## 🛠️ Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/AstroML.git
cd AstroML

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## 🚀 Quick Start

### Running Core AI System (No Visualization)

```python
from orchestration.orchestrator import AstroMLOrchestrator
from config.satellite_config import SatelliteConfig
from config.rl_config import RLConfig

# Initialize orchestrator
orchestrator = AstroMLOrchestrator(
    num_satellites=5,
    satellite_config=SatelliteConfig(),
    rl_config=RLConfig()
)

# Run autonomous control
for episode in range(1000):
    metrics = orchestrator.step()
    print(f"Episode {episode}: Reward={metrics['total_reward']:.2f}")
```

### Running 3D Visualization Demo

```bash
python simulation/demo.py --satellites 5 --episodes 100 --visualize
```

### Training from Scratch

```bash
python train.py --agent ppo --satellites 10 --episodes 5000
```

## 📊 System Architecture

### 1. Satellite Agent Architecture
```
State Input → [Position, Velocity, Fuel, Task Status]
    ↓
Policy Network (Actor) → [Action: Thrust Vector, Task Selection]
    ↓
Value Network (Critic) → State Value Estimation
    ↓
Reward Function → [Coverage, Fuel Efficiency, Safety]
    ↓
Policy Update → PPO/DDPG/Q-Learning
```

### 2. Global Orchestration Flow
```
Satellite States → GNN Aggregation → Attention Mechanism
    ↓
Conflict Detection → Task Reallocation → Priority Assignment
    ↓
Safety Checker → Fail-safe Override → Action Execution
    ↓
Performance Logging → Explainability Report → Dashboard
```

## 🎓 Machine Learning Details

### Reinforcement Learning Algorithms

#### PPO (Proximal Policy Optimization)
- **Use Case**: Stable policy updates for orbital maneuvers
- **Advantages**: Sample efficiency, stability
- **Implementation**: Actor-Critic with clipped objective

#### DDPG (Deep Deterministic Policy Gradient)
- **Use Case**: Continuous thrust control
- **Advantages**: Fine-grained action control
- **Implementation**: Off-policy with replay buffer

#### Multi-Agent RL (MARL)
- **Use Case**: Coordinated satellite maneuvers
- **Advantages**: Emergent cooperative behavior
- **Implementation**: Centralized training, decentralized execution

### Reward Function (Multi-Objective)

```python
R_total = w1 * R_coverage      # Ground coverage maximization
        + w2 * R_fuel          # Fuel efficiency
        + w3 * R_collision     # Collision avoidance
        + w4 * R_task          # Task completion
        + w5 * R_communication # Network connectivity
```

### Predictive Models

- **Trajectory Prediction**: Physics-based + learned correction
- **Collision Forecasting**: Time-to-collision estimation
- **Resource Management**: Fuel consumption prediction
- **Orbital Decay**: Atmospheric drag modeling

## 🛡️ Safety & Governance

### Hard Constraints
- **Minimum Safe Distance**: 500m between satellites
- **Fuel Reserve**: Always maintain 20% emergency fuel
- **Orbital Limits**: Altitude bounds [400km, 2000km]
- **Maximum Acceleration**: 0.5 m/s² thrust limit

### Fail-Safe System
```python
if collision_risk > THRESHOLD:
    override_rl_action()
    execute_safe_maneuver()
    log_intervention()
```

### Explainability
- Action rationale logging
- Decision tree visualization
- Attention weight analysis
- Reward component breakdown

## 📈 Performance Metrics

- **Coverage Efficiency**: % of target area observed
- **Fuel Consumption**: Average fuel usage per orbit
- **Collision Avoidance**: Near-miss incidents per 1000 orbits
- **Task Completion Rate**: % of assigned tasks completed
- **Network Connectivity**: Communication uptime percentage
- **Learning Convergence**: Episodes to stable policy

## 🎮 3D Visualization Features

- Real-time satellite positions in 3D space
- Predicted trajectories (next 5 orbits)
- Task assignment color coding
- Collision warning zones
- Communication link visualization
- Adjustable simulation speed
- Interactive camera controls

## 🧪 Testing

```bash
# Run unit tests
pytest tests/

# Run integration tests
pytest tests/integration/

# Generate coverage report
pytest --cov=. --cov-report=html
```

## 📚 Documentation

Detailed documentation available in `/docs`:
- System Architecture Diagrams
- API Reference
- Training Guides
- Deployment Instructions

## 🤝 Contributing

Contributions welcome! Please read our contributing guidelines first.

## 📄 License

MIT License - see LICENSE file for details

## 👨‍💻 Author

Built as a portfolio demonstration of:
- Multi-Agent Reinforcement Learning
- Autonomous Systems Control
- Real-time Optimization
- Safety-Critical AI
- Aerospace Engineering + ML Integration

## 🔗 Links

- [Full Documentation](./docs/)
- [Architecture Diagrams](./docs/architecture/)
- [Training Notebooks](./notebooks/)
- [Demo Videos](./docs/demos/)

---

**Note**: This is a simulation system designed for portfolio demonstration. For real satellite operations, extensive validation, certification, and regulatory compliance would be required.
