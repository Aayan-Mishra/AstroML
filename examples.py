"""
Simple Example: Using AstroML Core Components
Demonstrates the system without visualization (pure AI/RL).
"""

import numpy as np
from simulation.environment import SatelliteEnvironment
from agents.ppo_agent import PPOAgent
from config.rl_config import PPOConfig

def simple_example():
    """Simple example showing core functionality."""
    
    print("="*60)
    print("AstroML Simple Example - Core AI System")
    print("="*60)
    
    # 1. Create environment
    print("\n1. Creating satellite environment...")
    env = SatelliteEnvironment(
        num_satellites=3,  # Small constellation
        max_steps=500
    )
    print(f"   ✓ Environment created with {env.num_satellites} satellites")
    
    # 2. Create agents
    print("\n2. Initializing RL agents...")
    agents = {}
    for sat_id in range(env.num_satellites):
        agents[sat_id] = PPOAgent(
            satellite_id=sat_id,
            state_dim=env.observation_space.shape[0],
            action_dim=env.action_space.shape[0],
            config=PPOConfig()
        )
    print(f"   ✓ {len(agents)} PPO agents initialized")
    
    # 3. Training loop
    print("\n3. Running training episodes...")
    num_episodes = 5
    
    for episode in range(num_episodes):
        observations = env.reset()
        episode_reward = 0
        steps = 0
        
        # Episode loop
        while True:
            # Get actions from all agents
            actions = {}
            for sat_id, obs in observations.items():
                action, log_prob, value = agents[sat_id].select_action(obs)
                actions[sat_id] = action
            
            # Step environment
            next_observations, rewards, dones, info = env.step(actions)
            
            # Store transitions
            for sat_id in agents.keys():
                _, log_prob, value = agents[sat_id].select_action(observations[sat_id])
                agents[sat_id].store_transition(
                    observations[sat_id],
                    actions[sat_id],
                    rewards[sat_id],
                    value,
                    log_prob,
                    dones[sat_id]
                )
            
            # Update agents
            for agent in agents.values():
                metrics = agent.update()
            
            episode_reward += sum(rewards.values())
            steps += 1
            observations = next_observations
            
            if dones['__all__']:
                break
        
        print(f"   Episode {episode+1}: Reward={episode_reward:.2f}, Steps={steps}")
    
    print("\n4. Training complete!")
    
    # 4. Evaluation
    print("\n5. Evaluating trained agents...")
    observations = env.reset()
    eval_reward = 0
    eval_steps = 0
    
    # Disable training mode
    for agent in agents.values():
        agent.set_training(False)
    
    while eval_steps < 100:
        actions = {}
        for sat_id, obs in observations.items():
            action, _, _ = agents[sat_id].select_action(obs, deterministic=True)
            actions[sat_id] = action
        
        observations, rewards, dones, info = env.step(actions)
        eval_reward += sum(rewards.values())
        eval_steps += 1
        
        if dones['__all__']:
            break
    
    print(f"   Evaluation: Reward={eval_reward:.2f}, Steps={eval_steps}")
    
    # 5. Display statistics
    print("\n6. Agent Statistics:")
    for sat_id, agent in agents.items():
        stats = agent.get_statistics()
        print(f"   Satellite {sat_id}:")
        print(f"     Total Steps: {stats['total_steps']}")
        print(f"     Total Episodes: {stats['total_episodes']}")
        print(f"     Avg Reward: {stats['avg_reward_per_episode']:.2f}")
    
    print("\n" + "="*60)
    print("Example complete! Core AI system works independently.")
    print("="*60)


def physics_example():
    """Example demonstrating physics calculations."""
    
    print("\n" + "="*60)
    print("Physics Calculation Example")
    print("="*60)
    
    from utils.physics import OrbitalMechanics, OrbitalState
    
    # Create orbital mechanics calculator
    orbital_mech = OrbitalMechanics()
    
    # Define initial state (circular orbit at 550km altitude)
    altitude = 550_000  # meters
    r = orbital_mech.EARTH_RADIUS + altitude
    v = np.sqrt(orbital_mech.EARTH_MU / r)  # Circular orbit velocity
    
    state = OrbitalState(
        position=np.array([r, 0.0, 0.0]),
        velocity=np.array([0.0, v, 0.0]),
        time=0.0
    )
    
    print(f"\nInitial State:")
    print(f"  Altitude: {altitude/1000:.1f} km")
    print(f"  Velocity: {v:.1f} m/s")
    
    # Compute orbital elements
    elements = orbital_mech.compute_orbital_elements(state)
    print(f"\nOrbital Elements:")
    print(f"  Semi-major axis: {elements['semi_major_axis']/1000:.1f} km")
    print(f"  Eccentricity: {elements['eccentricity']:.6f}")
    print(f"  Inclination: {np.degrees(elements['inclination']):.2f}°")
    print(f"  Period: {elements['period']/60:.1f} minutes")
    
    # Propagate orbit with small thrust
    thrust = np.array([1.0, 0.0, 0.0])  # 1N thrust in x direction
    mass = 500.0  # kg
    dt = 10.0  # seconds
    
    next_state = orbital_mech.propagate_orbit(state, thrust, mass, dt)
    
    print(f"\nAfter {dt}s with {np.linalg.norm(thrust):.1f}N thrust:")
    print(f"  Position change: {np.linalg.norm(next_state.position - state.position):.2f} m")
    print(f"  Velocity change: {np.linalg.norm(next_state.velocity - state.velocity):.4f} m/s")
    
    print("\n" + "="*60)


def safety_example():
    """Example demonstrating safety constraints."""
    
    print("\n" + "="*60)
    print("Safety Constraints Example")
    print("="*60)
    
    from utils.safety import SafetyConstraints, SafetyLevel
    
    # Create safety checker
    safety = SafetyConstraints()
    
    # Test scenario 1: Low fuel
    print("\nScenario 1: Low Fuel Warning")
    state = {
        'position': np.array([7_000_000.0, 0.0, 0.0]),
        'fuel': 15.0,  # 15% fuel
        'fuel_capacity': 100.0,
        'mass': 500.0
    }
    action = np.array([0.5, 0.0, 0.0, 0.0])
    
    is_safe, violations = safety.check_all_constraints(state, action, [], 0.0)
    
    print(f"  Is Safe: {is_safe}")
    print(f"  Violations: {len(violations)}")
    for v in violations:
        print(f"    - [{v.level.name}] {v.description}")
    
    # Test scenario 2: Close approach
    print("\nScenario 2: Collision Warning")
    state1 = {
        'position': np.array([7_000_000.0, 0.0, 0.0]),
        'fuel': 50.0,
        'fuel_capacity': 100.0,
        'mass': 500.0
    }
    neighbor = {
        'position': np.array([7_000_300.0, 0.0, 0.0]),  # 300m away
    }
    
    is_safe, violations = safety.check_all_constraints(
        state1, action, [neighbor], 0.0
    )
    
    print(f"  Is Safe: {is_safe}")
    print(f"  Violations: {len(violations)}")
    for v in violations:
        print(f"    - [{v.level.name}] {v.description}")
    
    # Get safe action override
    print("\nGetting safe action override...")
    safe_action = safety.get_safe_action(state1, action, [neighbor])
    print(f"  Original action: {action[:3]}")
    print(f"  Safe action: {safe_action[:3]}")
    
    print("\n" + "="*60)


if __name__ == "__main__":
    print("\n" + "="*60)
    print("AstroML Core Examples")
    print("Demonstrating AI system without visualization")
    print("="*60)
    
    # Run examples
    simple_example()
    physics_example()
    safety_example()
    
    print("\n" + "="*60)
    print("All examples completed successfully!")
    print("="*60)
    print("\nNext steps:")
    print("  1. Run full demo:  python simulation/demo.py --visualize")
    print("  2. Start training: python train.py --episodes 1000")
    print("  3. Run tests:      pytest tests/")
    print("="*60 + "\n")
