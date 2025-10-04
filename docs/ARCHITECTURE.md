# AstroML System Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     AstroML Orchestrator                        │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │           Global AI Coordination Layer                   │   │
│  │  • Task Allocation                                       │   │
│  │  • Conflict Resolution                                   │   │
│  │  • Safety Monitoring                                     │   │
│  │  • Performance Optimization                              │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                            ▲ ▼
         ┌──────────────────┼──────────────────┐
         │                  │                  │
    ┌────▼────┐       ┌────▼────┐       ┌────▼────┐
    │Satellite│       │Satellite│       │Satellite│
    │ Agent 1 │       │ Agent 2 │  ...  │ Agent N │
    │  (RL)   │       │  (RL)   │       │  (RL)   │
    └────┬────┘       └────┬────┘       └────┬────┘
         │                  │                  │
         └──────────────────┼──────────────────┘
                            ▼
         ┌──────────────────────────────────────┐
         │      Satellite Environment           │
         │  • Orbital Mechanics                 │
         │  • Physics Simulation                │
         │  • Reward Computation                │
         │  • State Management                  │
         └──────────────────────────────────────┘
```

## Component Architecture

### 1. Satellite Agents (agents/)
```
BaseSatelliteAgent (Abstract)
    ├── PPOAgent
    │   ├── Actor-Critic Network
    │   ├── Rollout Buffer
    │   └── PPO Update Logic
    └── DDPGAgent
        ├── Actor Network
        ├── Critic Network
        ├── Target Networks
        └── Replay Buffer
```

### 2. Global Orchestration (orchestration/)
```
AstroMLOrchestrator
    ├── Conflict Detection
    ├── Task Allocation
    ├── Safety Override
    └── Global Optimization
```

### 3. Physics & Utilities (utils/)
```
OrbitalMechanics
    ├── Gravitational Acceleration
    ├── Orbit Propagation (RK4)
    ├── Orbital Elements
    └── J2 Perturbation

CollisionDetection
    ├── Closest Approach
    └── Risk Assessment

RewardFunction
    ├── Coverage Reward
    ├── Fuel Efficiency
    ├── Collision Avoidance
    ├── Task Completion
    └── Communication Quality

SafetyConstraints
    ├── Constraint Checking
    ├── Fail-Safe Override
    └── Violation Logging
```

### 4. Simulation (simulation/)
```
SatelliteEnvironment (Gym)
    ├── State Management
    ├── Action Application
    ├── Reward Computation
    └── Episode Management

Visualizer3D (Optional)
    ├── 3D Satellite Rendering
    ├── Trajectory Display
    └── Communication Links
```

## Data Flow

```
1. Observation Collection
   Environment → Satellite States → Agents

2. Action Selection
   Agents → Proposed Actions → Orchestrator

3. Safety & Coordination
   Orchestrator → Conflict Resolution → Safe Actions

4. Environment Update
   Safe Actions → Physics Simulation → New States

5. Reward Computation
   New States → Reward Function → Rewards → Agents

6. Policy Update
   Agents → RL Update → Improved Policy
```

## Training Pipeline

```
┌────────────────────────────────────────────────────┐
│                   Training Loop                    │
│                                                    │
│  1. Reset Environment                              │
│       ↓                                            │
│  2. Collect Experience                             │
│       ↓                                            │
│  3. Apply Orchestration                            │
│       ↓                                            │
│  4. Compute Rewards                                │
│       ↓                                            │
│  5. Update Agents (PPO/DDPG)                       │
│       ↓                                            │
│  6. Log Metrics                                    │
│       ↓                                            │
│  7. Evaluate & Save                                │
└────────────────────────────────────────────────────┘
```

## Key Features

### Multi-Objective Optimization
- Coverage Maximization
- Fuel Efficiency
- Collision Avoidance
- Task Completion
- Network Connectivity

### Safety & Governance
- Hard Constraints Enforcement
- Real-time Violation Detection
- Automatic Safety Overrides
- Complete Action Logging
- Explainable Decisions

### Adaptive Learning
- Continuous Policy Updates
- Dynamic Reward Shaping
- Curriculum Learning
- Multi-Agent Coordination

## Technology Stack

- **Deep Learning**: PyTorch
- **RL Algorithms**: PPO, DDPG
- **Physics**: Orbital Mechanics (Newtonian + J2)
- **Visualization**: Matplotlib 3D
- **Logging**: TensorBoard, Custom Loggers
