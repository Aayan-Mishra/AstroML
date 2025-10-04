#!/usr/bin/env python3
"""
Quick Demo - See AstroML in Action!
Fast training to show smart satellite behavior.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import torch
import numpy as np
from simulation.environment import SatelliteEnvironment
from simulation.visualizer_3d import Visualizer3D
from simulation.renderer_3d import WebGLRenderer
from agents.ppo_agent import PPOAgent
from config.rl_config import PPOConfig
from config.satellite_config import SatelliteConfig

def quick_demo():
    """
    Quick demo with optimized settings for fast, smart learning.
    
    Settings:
    - 3 satellites (easier to visualize, faster)
    - 100 episodes (enough to see learning)
    - 500 steps per episode (shorter episodes)
    - Custom policy enabled (smart learning)
    - Higher learning rate (faster convergence)
    
    Expected runtime: 5-8 minutes
    Expected results: Coverage > 0.4, No collisions
    """
    print("\n" + "="*70)
    print("🚀 AstroML QUICK DEMO - Smart Satellite Control")
    print("="*70)
    print("\nSettings:")
    print("  • 3 Satellites")
    print("  • 100 Episodes") 
    print("  • Custom Policy (Physics-Informed + Attention)")
    print("  • Expected Time: 5-8 minutes")
    print("\n" + "="*70 + "\n")
    
    # Set seeds
    np.random.seed(42)
    torch.manual_seed(42)
    
    # Create environment with shorter episodes
    num_satellites = 3
    max_steps = 500  # Shorter episodes
    
    sat_config = SatelliteConfig()
    env = SatelliteEnvironment(
        num_satellites=num_satellites,
        satellite_config=sat_config,
        max_steps=max_steps
    )
    
    # Increase coverage reward weight for faster learning
    env.reward_function.weights['coverage'] = 5.0  # Increased from 1.0
    env.reward_function.weights['fuel'] = 0.3  # Reduced
    env.reward_function.weights['collision'] = 3.0  # Keep safety high
    
    # Create agents with custom policy and optimized config
    agents = []
    state_dim = env.observation_space.shape[0]
    action_dim = env.action_space.shape[0]
    
    # Optimized PPO config for faster learning
    ppo_config = PPOConfig()
    ppo_config.learning_rate = 1e-3  # Even higher LR for faster learning
    ppo_config.clip_epsilon = 0.2
    ppo_config.value_coef = 0.5
    ppo_config.entropy_coef = 0.05  # Much more exploration
    ppo_config.update_epochs = 5  # Fewer epochs per update
    ppo_config.batch_size = 128  # Smaller batches
    
    print("Creating agents with custom policy...")
    for sat_id in range(num_satellites):
        agent = PPOAgent(
            satellite_id=sat_id,
            state_dim=state_dim,
            action_dim=action_dim,
            config=ppo_config,
            use_custom_policy=True,
            policy_type='custom'
        )
        agents.append(agent)
    
    print("✓ Agents ready!\n")
    
    # Training loop
    total_episodes = 100
    eval_interval = 20
    
    print("Starting training...\n")
    
    best_coverage = 0.0
    episode_rewards = []
    episode_coverages = []
    
    for episode in range(total_episodes):
        # Reset environment
        obs_dict = env.reset()
        episode_reward = 0
        step_count = 0
        
        # Episode loop
        for step in range(max_steps):
            actions = {}
            log_probs = {}
            values = {}
            
            # Get actions from all agents
            for sat_id in range(num_satellites):
                obs = obs_dict[sat_id]
                action_data = agents[sat_id].select_action(obs, deterministic=False)
                
                # PPO returns (action, log_prob, value)
                if isinstance(action_data, tuple) and len(action_data) == 3:
                    action, log_prob, value = action_data
                    actions[sat_id] = action
                    log_probs[sat_id] = log_prob
                    values[sat_id] = value
                else:
                    actions[sat_id] = action_data
                    log_probs[sat_id] = 0.0
                    values[sat_id] = 0.0
            
            # Environment step
            next_obs_dict, rewards, dones, info = env.step(actions)
            
            # Check if episode is done (use first satellite's done status)
            done = dones if isinstance(dones, bool) else (dones[0] if isinstance(dones, dict) else False)
            
            # Store experiences
            for sat_id in range(num_satellites):
                agents[sat_id].store_transition(
                    obs_dict[sat_id],
                    actions[sat_id],
                    rewards[sat_id],
                    values[sat_id],
                    log_probs[sat_id],
                    done
                )
            
            obs_dict = next_obs_dict
            episode_reward += sum(rewards.values())
            step_count += 1
            
            if done:
                break
        
        # Update agents
        for agent in agents:
            agent.update()
        
        # Track metrics
        episode_rewards.append(episode_reward / num_satellites)
        coverage = info.get('coverage', 0.0)
        episode_coverages.append(coverage)
        
        if coverage > best_coverage:
            best_coverage = coverage
        
        # Print progress
        if (episode + 1) % eval_interval == 0:
            recent_rewards = episode_rewards[-eval_interval:]
            recent_coverage = episode_coverages[-eval_interval:]
            
            print(f"\n{'='*70}")
            print(f"Episode {episode + 1}/{total_episodes}")
            print(f"{'='*70}")
            print(f"  Mean Reward:        {np.mean(recent_rewards):8.2f}")
            print(f"  Std Reward:         {np.std(recent_rewards):8.2f}")
            print(f"  Mean Coverage:      {np.mean(recent_coverage):8.4f}")
            print(f"  Best Coverage:      {best_coverage:8.4f}")
            print(f"  Collisions:         {info.get('collisions', 0)}")
            print(f"  Avg Steps/Episode:  {step_count:8.0f}")
            
            # Show progress indicators
            if np.mean(recent_coverage) > 0:
                print(f"\n  🎯 Satellites are covering targets!")
            if info.get('collisions', 0) == 0:
                print(f"  ✅ No collisions - Safe operation!")
            if np.mean(recent_rewards) > 100:
                print(f"  📈 Learning is progressing well!")
    
    # Final summary
    print("\n" + "="*70)
    print("🎉 DEMO COMPLETE!")
    print("="*70)
    print("\nFinal Results:")
    print(f"  Best Coverage Achieved:    {best_coverage:.4f}")
    print(f"  Final Mean Reward:         {np.mean(episode_rewards[-20:]):.2f}")
    print(f"  Total Collisions:          {info.get('total_collisions', 0)}")
    
    # Performance assessment
    print("\n" + "="*70)
    print("Performance Assessment:")
    print("="*70)
    
    if best_coverage > 0.5:
        print("  🌟 EXCELLENT - High coverage achieved!")
    elif best_coverage > 0.3:
        print("  ✅ GOOD - Satellites learned coverage behavior")
    elif best_coverage > 0.1:
        print("  📊 MODERATE - Some coverage, needs more training")
    else:
        print("  ⚠️  LOW - Coverage needs improvement")
    
    if info.get('total_collisions', 0) == 0:
        print("  🛡️  PERFECT SAFETY - Zero collisions!")
    elif info.get('total_collisions', 0) < 3:
        print("  ✅ GOOD SAFETY - Very few collisions")
    else:
        print("  ⚠️  Safety needs improvement")
    
    if np.mean(episode_rewards[-20:]) > 150:
        print("  🚀 STRONG LEARNING - High reward performance")
    elif np.mean(episode_rewards[-20:]) > 100:
        print("  ✅ GOOD LEARNING - Positive reward trend")
    else:
        print("  📈 LEARNING IN PROGRESS - Needs more episodes")
    
    print("\n" + "="*70)
    print("\n💡 To train longer for better performance:")
    print("   python3 train.py --algorithm ppo --satellites 3 --episodes 500")
    print("\n💡 To try more satellites:")
    print("   python3 train.py --algorithm ppo --satellites 10 --episodes 1000")
    print("\n" + "="*70 + "\n")
    
    # Launch 3D visualization
    print("\n" + "="*70)
    print("🎬 LAUNCHING 3D VISUALIZATION")
    print("="*70)
    print("\nShowing trained satellites in action...")
    print("Watch them:")
    print("  • Navigate in orbit")
    print("  • Avoid collisions") 
    print("  • Cover ground targets")
    print("\nClose the window when done to exit.\n")
    
    visualize_trained_agents(env, agents, num_episodes=3, max_steps=200)

def visualize_trained_agents(env, agents, num_episodes=3, max_steps=200):
    """
    Run trained agents and visualize with WebGL renderer.
    
    Args:
        env: Environment
        agents: Trained agents
        num_episodes: Number of episodes to visualize
        max_steps: Steps per episode
    """
    print("\nInitializing WebGL 3D renderer...")
    
    # Create WebGL renderer
    renderer = WebGLRenderer(
        earth_radius=6_371_000.0,
        scale_factor=1e-6,
        max_trajectory_points=500
    )
    
    # Add ground targets (persistent across episodes)
    for idx, target_pos in enumerate(env.ground_targets):
        renderer.add_ground_target(idx, target_pos, covered=False)
    
    print("\nRecording episodes...")
    
    for episode in range(num_episodes):
        print(f"\n▶ Recording Episode {episode + 1}/{num_episodes}...", end=" ")
        
        # Reset environment
        obs_dict = env.reset()
        episode_steps = 0
        
        for step in range(max_steps):
            # Get actions (deterministic for cleaner behavior)
            actions = {}
            for sat_id in range(len(agents)):
                obs = obs_dict[sat_id]
                action_data = agents[sat_id].select_action(obs, deterministic=True)
                if isinstance(action_data, tuple):
                    action = action_data[0]
                else:
                    action = action_data
                actions[sat_id] = action
            
            # Step environment
            obs_dict, rewards, dones, info = env.step(actions)
            
            # Add satellites to renderer
            for sat_id, state in env.satellite_states.items():
                renderer.add_satellite(
                    sat_id=sat_id,
                    position=state.position,
                    velocity=state.velocity,
                    fuel=state.fuel
                )
            
            # Update which targets are covered (from environment info)
            if 'covered_targets' in info:
                covered_ids = []
                for idx in range(len(env.ground_targets)):
                    target_pos = env.ground_targets[idx]
                    for sat_id, state in env.satellite_states.items():
                        if env.coverage_calculator.is_target_visible(
                            state.position, target_pos, min_elevation=np.radians(10)
                        ):
                            covered_ids.append(idx)
                            break
                renderer.update_coverage(covered_ids)
            
            # Add communication links between close satellites
            sat_ids = list(env.satellite_states.keys())
            for i in range(len(sat_ids)):
                for j in range(i+1, len(sat_ids)):
                    sat1 = env.satellite_states[sat_ids[i]]
                    sat2 = env.satellite_states[sat_ids[j]]
                    dist = np.linalg.norm(sat1.position - sat2.position)
                    max_comm_range = 10_000_000  # 10,000 km
                    if dist < max_comm_range:
                        strength = 1.0 - (dist / max_comm_range)
                        renderer.add_communication_link(sat_ids[i], sat_ids[j], strength)
            
            # Capture frame
            renderer.capture_frame()
            episode_steps = step + 1
            
            # Check if done
            done = dones if isinstance(dones, bool) else False
            if done:
                break
        
        coverage = info.get('coverage', 0.0)
        print(f"✓ ({episode_steps} steps, coverage: {coverage:.3f})")
    
    # Generate and open visualization
    print("\n" + "="*70)
    print("🎬 GENERATING INTERACTIVE 3D VISUALIZATION")
    print("="*70)
    print("\nCreating HTML file...")
    output_path = renderer.show(auto_open=True)
    
    print("\n" + "="*70)
    print("✅ VISUALIZATION READY!")
    print("="*70)
    print(f"\nOpened in your browser: {output_path}")
    print("\n🎮 Interactive Controls:")
    print("  • ▶️  Play/Pause animation")
    print("  • 🖱️  Click and drag to rotate camera")
    print("  • 🔍 Scroll wheel to zoom")
    print("  • ⚙️  Toggle display options (trajectories, targets, comm links)")
    print("  • 🎚️  Adjust playback speed (0.1x - 5x)")
    print("  • 📹 View presets (Top, Side, Free)")
    print("\n💡 Features:")
    print("  • Real-time coverage tracking")
    print("  • Satellite trajectories with history")
    print("  • Communication link visualization")
    print("  • Ground target status (green = covered)")
    print("  • Smooth WebGL rendering")
    print("\n" + "="*70 + "\n")

if __name__ == "__main__":
    try:
        quick_demo()
    except KeyboardInterrupt:
        print("\n\n⚠️  Demo interrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
