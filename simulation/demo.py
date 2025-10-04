"""
Interactive Demo Script
Demonstrates AstroML system with 3D visualization (optional).
"""

import numpy as np
import argparse
from typing import Dict

from simulation.environment import SatelliteEnvironment
from simulation.visualizer_3d import Visualizer3D
from agents.ppo_agent import PPOAgent
from agents.ddpg_agent import DDPGAgent
from orchestration.orchestrator import AstroMLOrchestrator
from utils.physics import OrbitalMechanics
from utils.rewards import RewardFunction
from utils.safety import SafetyConstraints, GovernanceLogger
from utils.logger import PerformanceLogger, TensorBoardLogger
from config.satellite_config import SatelliteConfig, ConstellationConfig
from config.rl_config import PPOConfig, DDPGConfig


def run_demo(
    num_satellites: int = 5,
    num_episodes: int = 10,
    max_steps: int = 1000,
    algorithm: str = 'ppo',
    visualize: bool = True,
    render_interval: int = 10
):
    """
    Run AstroML demonstration.
    
    Args:
        num_satellites: Number of satellites
        num_episodes: Number of episodes to run
        max_steps: Maximum steps per episode
        algorithm: RL algorithm ('ppo' or 'ddpg')
        visualize: Whether to show 3D visualization
        render_interval: Update visualization every N steps
    """
    print("="*80)
    print("AstroML: Autonomous Multi-Agent Satellite Orchestration")
    print("="*80)
    print(f"\nConfiguration:")
    print(f"  Satellites: {num_satellites}")
    print(f"  Algorithm: {algorithm.upper()}")
    print(f"  Episodes: {num_episodes}")
    print(f"  Max Steps: {max_steps}")
    print(f"  Visualization: {'Enabled' if visualize else 'Disabled'}")
    print("\n" + "="*80 + "\n")
    
    # Initialize environment
    env = SatelliteEnvironment(
        num_satellites=num_satellites,
        max_steps=max_steps
    )
    
    # Initialize agents
    agents = []
    state_dim = env.observation_space.shape[0]
    action_dim = env.action_space.shape[0]
    
    for sat_id in range(num_satellites):
        if algorithm == 'ppo':
            agent = PPOAgent(
                satellite_id=sat_id,
                state_dim=state_dim,
                action_dim=action_dim,
                config=PPOConfig()
            )
        elif algorithm == 'ddpg':
            agent = DDPGAgent(
                satellite_id=sat_id,
                state_dim=state_dim,
                action_dim=action_dim,
                config=DDPGConfig()
            )
        else:
            raise ValueError(f"Unknown algorithm: {algorithm}")
        
        agents.append(agent)
    
    # Initialize orchestrator
    orchestrator = AstroMLOrchestrator(
        num_satellites=num_satellites,
        agents=agents,
        orbital_mechanics=OrbitalMechanics(),
        reward_function=RewardFunction(),
        safety_constraints=SafetyConstraints(),
        governance_logger=GovernanceLogger()
    )
    
    # Initialize loggers
    perf_logger = PerformanceLogger()
    tb_logger = TensorBoardLogger() if not visualize else None
    
    # Initialize visualizer
    visualizer = Visualizer3D() if visualize else None
    
    # Training loop
    for episode in range(num_episodes):
        print(f"\n{'='*80}")
        print(f"Episode {episode + 1}/{num_episodes}")
        print(f"{'='*80}")
        
        observations = env.reset()
        perf_logger.start_episode(episode)
        
        episode_reward = 0.0
        episode_steps = 0
        
        for step in range(max_steps):
            # Get actions from agents
            actions = {}
            for sat_id, obs in observations.items():
                action_data = agents[sat_id].select_action(obs, deterministic=False)
                if isinstance(action_data, tuple):
                    actions[sat_id] = action_data[0]
                else:
                    actions[sat_id] = action_data
            
            # Apply orchestration (safety checks, conflict resolution)
            orchestration_result = orchestrator.step(
                env.satellite_states,
                env.dt
            )
            
            # Use safe actions from orchestrator
            safe_actions = orchestration_result['actions']
            
            # Environment step
            next_observations, rewards, dones, info = env.step(safe_actions)
            
            # Update agents
            for sat_id in range(num_satellites):
                if algorithm == 'ppo':
                    # PPO uses special storage
                    _, log_prob, value = agents[sat_id].select_action(
                        observations[sat_id], deterministic=False
                    )
                    agents[sat_id].store_transition(
                        observations[sat_id],
                        actions[sat_id],
                        rewards[sat_id],
                        value,
                        log_prob,
                        dones[sat_id]
                    )
                    
                    # Update policy when buffer is full
                    metrics = agents[sat_id].update()
                    
                elif algorithm == 'ddpg':
                    metrics = agents[sat_id].update(
                        observations[sat_id],
                        actions[sat_id],
                        rewards[sat_id],
                        next_observations[sat_id],
                        dones[sat_id]
                    )
                
                # Log training metrics
                if metrics and tb_logger:
                    if 'policy_loss' in metrics:
                        tb_logger.log_scalar(
                            f'Agent_{sat_id}/policy_loss',
                            metrics['policy_loss'],
                            step
                        )
            
            # Log step
            total_reward = sum(rewards.values())
            perf_logger.log_step(
                reward=total_reward,
                action=actions[0],  # Just log first satellite
                state=observations[0],
                info=info
            )
            
            episode_reward += total_reward
            episode_steps += 1
            
            # Update visualization
            if visualize and step % render_interval == 0:
                visualizer.update(
                    env.satellite_states,
                    show_trajectories=True,
                    show_comm_links=True
                )
                
                # Add info text
                info_text = (
                    f"Episode: {episode + 1}/{num_episodes}\n"
                    f"Step: {step}/{max_steps}\n"
                    f"Reward: {total_reward:.2f}\n"
                    f"Safety Overrides: {orchestration_result['safety_overrides']}\n"
                    f"Conflicts: {len(orchestration_result['conflicts'])}"
                )
                visualizer.add_info_text(info_text)
            
            # Print progress
            if step % 100 == 0:
                print(f"  Step {step:4d} | "
                      f"Reward: {total_reward:7.2f} | "
                      f"Avg Reward: {episode_reward/(step+1):7.2f} | "
                      f"Overrides: {orchestration_result['safety_overrides']:3d}")
            
            observations = next_observations
            
            if dones['__all__']:
                break
        
        # End episode
        perf_logger.end_episode()
        
        # Print episode summary
        print(f"\n{'='*80}")
        print(f"Episode {episode + 1} Summary:")
        print(f"  Total Reward: {episode_reward:.2f}")
        print(f"  Episode Length: {episode_steps}")
        print(f"  Average Reward: {episode_reward/episode_steps:.2f}")
        print(f"  Safety Overrides: {orchestration_result['safety_overrides']}")
        print(f"  Conflicts Resolved: {orchestration_result['conflicts_resolved']}")
        print(f"{'='*80}\n")
    
    # Final statistics
    print("\n" + "="*80)
    print("Training Complete!")
    print("="*80)
    
    stats = perf_logger.get_recent_stats()
    print("\nFinal Statistics:")
    print(f"  Mean Reward: {stats.get('mean_reward', 0):.2f}")
    print(f"  Std Reward: {stats.get('std_reward', 0):.2f}")
    print(f"  Mean Coverage: {stats.get('mean_coverage', 0):.2f}")
    print(f"  Total Collisions: {stats.get('total_collisions', 0)}")
    print(f"  Mean Tasks Completed: {stats.get('mean_tasks_completed', 0):.2f}")
    
    # Save results
    perf_logger.export_to_json("demo_results.json")
    perf_logger.plot_training_curves("demo_training_curves.png")
    
    # Export governance report
    orchestrator.governance_logger.export_audit_report("demo_audit_report.json")
    
    print("\nResults saved:")
    print("  - demo_results.json")
    print("  - demo_training_curves.png")
    print("  - demo_audit_report.json")
    
    if visualize:
        print("\nVisualization window will remain open. Close to exit.")
        visualizer.show()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="AstroML Interactive Demo"
    )
    parser.add_argument(
        '--satellites', type=int, default=5,
        help='Number of satellites (default: 5)'
    )
    parser.add_argument(
        '--episodes', type=int, default=10,
        help='Number of episodes (default: 10)'
    )
    parser.add_argument(
        '--steps', type=int, default=1000,
        help='Maximum steps per episode (default: 1000)'
    )
    parser.add_argument(
        '--algorithm', type=str, default='ppo', choices=['ppo', 'ddpg'],
        help='RL algorithm (default: ppo)'
    )
    parser.add_argument(
        '--visualize', action='store_true',
        help='Enable 3D visualization'
    )
    parser.add_argument(
        '--render-interval', type=int, default=10,
        help='Visualization update interval (default: 10)'
    )
    
    args = parser.parse_args()
    
    run_demo(
        num_satellites=args.satellites,
        num_episodes=args.episodes,
        max_steps=args.steps,
        algorithm=args.algorithm,
        visualize=args.visualize,
        render_interval=args.render_interval
    )
