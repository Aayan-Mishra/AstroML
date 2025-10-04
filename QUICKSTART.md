# Quick Start Examples

## 1. Run Interactive Demo (with 3D visualization)

```bash
python simulation/demo.py --satellites 5 --episodes 10 --visualize
```

## 2. Train Agents (no visualization)

```bash
python train.py --algorithm ppo --satellites 10 --episodes 1000
```

## 3. Custom Training Script

```python
from simulation.environment import SatelliteEnvironment
from agents.ppo_agent import PPOAgent
from config.rl_config import PPOConfig

# Create environment
env = SatelliteEnvironment(num_satellites=5)

# Create agent
agent = PPOAgent(
    satellite_id=0,
    state_dim=15,
    action_dim=4,
    config=PPOConfig()
)

# Training loop
for episode in range(100):
    obs = env.reset()
    done = False
    
    while not done:
        action, log_prob, value = agent.select_action(obs[0])
        next_obs, reward, done_dict, info = env.step({0: action})
        
        agent.store_transition(obs[0], action, reward[0], value, log_prob, done_dict[0])
        metrics = agent.update()
        
        obs = next_obs
        done = done_dict['__all__']
```

## 4. Evaluate Trained Model

```python
from agents.ppo_agent import PPOAgent

# Load trained agent
agent = PPOAgent(satellite_id=0, state_dim=15, action_dim=4, config=PPOConfig())
agent.load("checkpoints/best_agent_0.pth")
agent.set_training(False)

# Evaluate
env = SatelliteEnvironment(num_satellites=5)
obs = env.reset()

for step in range(1000):
    action, _, _ = agent.select_action(obs[0], deterministic=True)
    next_obs, reward, done, info = env.step({0: action})
    obs = next_obs
```

## 5. Architecture Diagrams

See `docs/architecture/` for system diagrams.

## 6. Jupyter Notebooks

See `notebooks/` for analysis and visualization examples.
