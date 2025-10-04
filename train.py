"""
Main Training Script for AstroML
Train satellite agents using multi-agent reinforcement learning.
"""

import argparse
import os
import torch
import numpy as np
from datetime import datetime

from simulation.environment import SatelliteEnvironment
from agents.ppo_agent import PPOAgent
from agents.ddpg_agent import DDPGAgent
from orchestration.orchestrator import AstroMLOrchestrator
from utils.physics import OrbitalMechanics
from utils.rewards import RewardFunction
from utils.safety import SafetyConstraints, GovernanceLogger
from utils.logger import PerformanceLogger, TensorBoardLogger
from utils.training_dashboard import TrainingDashboard, TrainingMetrics
from config.satellite_config import SatelliteConfig, ConstellationConfig
from config.rl_config import PPOConfig, DDPGConfig, RLConfig


def train(
    algorithm: str = 'ppo',
    num_satellites: int = 6,
    total_episodes: int = 1000,
    max_steps: int = 500,
    hidden_dim: int = 256,
    num_heads: int = 4,
    lr: float = 3e-4,
    gamma: float = 0.99,
    batch_size: int = 64,
    eval_interval: int = 100,
    save_interval: int = 500,
    checkpoint_dir: str = './checkpoints',
    log_dir: str = './logs',
    seed: int = 42,
    use_ngrok: bool = False,
    ngrok_token: str = None
):
    """
    Train AstroML system.
    
    Args:
        algorithm: RL algorithm ('ppo' or 'ddpg')
        num_satellites: Number of satellites
        total_episodes: Total training episodes
        max_steps: Maximum steps per episode
        eval_interval: Evaluate every N episodes
        save_interval: Save checkpoints every N episodes
        checkpoint_dir: Directory for checkpoints
        log_dir: Directory for logs
        seed: Random seed
        use_custom_policy: Use domain-specific custom policy
        policy_type: Type of custom policy ('custom', 'hierarchical', 'simple')
    """
    # Set seeds
    np.random.seed(seed)
    torch.manual_seed(seed)
    
    # Create directories
    os.makedirs(checkpoint_dir, exist_ok=True)
    os.makedirs(log_dir, exist_ok=True)
    
    # Timestamp for this run
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_name = f"{algorithm}_{num_satellites}sats_{timestamp}"
    
    # Initialize beautiful dashboard
    dashboard = TrainingDashboard(
        total_episodes=total_episodes,
        num_satellites=num_satellites,
        algorithm=algorithm,
        web_port=8000,
        use_ngrok=use_ngrok,
        ngrok_auth_token=ngrok_token or os.environ.get('NGROK_AUTH_TOKEN')
    )
    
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
                config=PPOConfig(),
                use_custom_policy=use_custom_policy,
                policy_type=policy_type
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
    perf_logger = PerformanceLogger(log_dir)
    tb_logger = TensorBoardLogger(f"{log_dir}/{run_name}")
    
    # Training loop
    best_reward = -float('inf')
    
    for episode in range(total_episodes):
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
            
            # Apply orchestration
            orchestration_result = orchestrator.step(
                env.satellite_states,
                env.dt
            )
            
            safe_actions = orchestration_result['actions']
            
            # Environment step
            next_observations, rewards, dones, info = env.step(safe_actions)
            
            # Update agents
            for sat_id in range(num_satellites):
                if algorithm == 'ppo':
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
                if metrics:
                    for key, value in metrics.items():
                        tb_logger.log_scalar(
                            f'Agent_{sat_id}/{key}',
                            value,
                            episode * max_steps + step
                        )
            
            # Log step
            total_reward = sum(rewards.values())
            perf_logger.log_step(
                reward=total_reward,
                action=actions[0],
                state=observations[0],
                info=info
            )
            
            episode_reward += total_reward
            episode_steps += 1
            
            observations = next_observations
            
            if dones['__all__']:
                break
        
        # End episode
        perf_logger.end_episode()
        
        # Log episode metrics
        episode_metrics = perf_logger.episode_history[-1]
        tb_logger.log_episode_metrics(episode_metrics)
        
        # Update dashboard every episode
        stats = perf_logger.get_recent_stats(n_episodes=min(100, episode + 1))
        metrics = TrainingMetrics(
            episode=episode,
            total_episodes=total_episodes,
            episode_reward=episode_reward,
            episode_length=episode_steps,
            mean_reward=stats.get('mean_reward', 0),
            std_reward=stats.get('std_reward', 0),
            mean_coverage=stats.get('mean_coverage', 0),
            max_coverage=stats.get('max_coverage', 0),
            collisions=stats.get('total_collisions', 0),
            safety_overrides=orchestration_result['safety_overrides'],
            elapsed_time=0,  # Will be calculated in dashboard
            episodes_per_sec=0,  # Will be calculated in dashboard
            best_reward=best_reward
        )
        dashboard.update(metrics)
        
        # Evaluation
        if episode % eval_interval == 0 and episode > 0:
            stats = perf_logger.get_recent_stats(n_episodes=eval_interval)
            eval_metrics = TrainingMetrics(
                episode=episode,
                total_episodes=total_episodes,
                episode_reward=episode_reward,
                episode_length=episode_steps,
                mean_reward=stats.get('mean_reward', 0),
                std_reward=stats.get('std_reward', 0),
                mean_coverage=stats.get('mean_coverage', 0),
                max_coverage=stats.get('max_coverage', 0),
                collisions=stats.get('total_collisions', 0),
                safety_overrides=orchestration_result['safety_overrides'],
                elapsed_time=0,
                episodes_per_sec=0,
                best_reward=best_reward
            )
            dashboard.print_evaluation(eval_metrics)
            
            # Save best model
            if stats.get('mean_reward', -float('inf')) > best_reward:
                best_reward = stats['mean_reward']
                for sat_id, agent in enumerate(agents):
                    agent.save(f"{checkpoint_dir}/best_agent_{sat_id}_{run_name}.pth")
        
        # Save checkpoints
        if episode % save_interval == 0 and episode > 0:
            checkpoint_path = f"{checkpoint_dir}/checkpoint_ep{episode}_{run_name}"
            for sat_id, agent in enumerate(agents):
                agent.save(f"{checkpoint_path}_agent{sat_id}.pth")
            dashboard.print_checkpoint(episode, checkpoint_path)
    
    # Training complete
    final_stats = perf_logger.get_recent_stats(n_episodes=min(100, total_episodes))
    final_metrics = TrainingMetrics(
        episode=total_episodes,
        total_episodes=total_episodes,
        episode_reward=episode_reward,
        episode_length=episode_steps,
        mean_reward=final_stats.get('mean_reward', 0),
        std_reward=final_stats.get('std_reward', 0),
        mean_coverage=final_stats.get('mean_coverage', 0),
        max_coverage=final_stats.get('max_coverage', 0),
        collisions=final_stats.get('total_collisions', 0),
        safety_overrides=0,
        elapsed_time=0,
        episodes_per_sec=0,
        best_reward=best_reward
    )
    dashboard.print_completion(final_metrics)
    
    # Save final models
    for sat_id, agent in enumerate(agents):
        agent.save(f"{checkpoint_dir}/final_agent_{sat_id}_{run_name}.pth")
    
    # Export logs
    perf_logger.export_to_json(f"{log_dir}/training_history_{run_name}.json")
    perf_logger.plot_training_curves(f"{log_dir}/training_curves_{run_name}.png")
    orchestrator.governance_logger.export_audit_report(
        f"{log_dir}/audit_report_{run_name}.json"
    )
    
    # Final statistics
    stats = perf_logger.get_recent_stats()
    print("\nFinal Statistics:")
    print(f"  Mean Reward: {stats.get('mean_reward', 0):.2f}")
    print(f"  Best Reward: {best_reward:.2f}")
    print(f"  Mean Coverage: {stats.get('mean_coverage', 0):.4f}")
    print(f"  Total Collisions: {stats.get('total_collisions', 0)}")
    
    print(f"\nResults saved in: {log_dir}")
    print(f"Models saved in: {checkpoint_dir}")
    
    tb_logger.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train AstroML System")
    
    parser.add_argument('--algorithm', type=str, default='ppo',
                       choices=['ppo', 'ddpg'],
                       help='RL algorithm')
    parser.add_argument('--satellites', type=int, default=5,
                       help='Number of satellites')
    parser.add_argument('--episodes', type=int, default=1000,
                       help='Total training episodes')
    parser.add_argument('--steps', type=int, default=5000,
                       help='Maximum steps per episode')
    parser.add_argument('--eval-interval', type=int, default=50,
                       help='Evaluation interval')
    parser.add_argument('--save-interval', type=int, default=100,
                       help='Checkpoint save interval')
    parser.add_argument('--checkpoint-dir', type=str, default='./checkpoints',
                       help='Checkpoint directory')
    parser.add_argument('--log-dir', type=str, default='./logs',
                       help='Log directory')
    parser.add_argument('--seed', type=int, default=42,
                       help='Random seed')
    parser.add_argument('--custom-policy', action='store_true', default=True,
                       help='Use custom domain-specific policy')
    parser.add_argument('--policy-type', type=str, default='custom',
                       choices=['custom', 'hierarchical', 'simple'],
                       help='Type of custom policy')
    
    args = parser.parse_args()
    
    train(
        algorithm=args.algorithm,
        num_satellites=args.satellites,
        total_episodes=args.episodes,
        max_steps=args.steps,
        eval_interval=args.eval_interval,
        save_interval=args.save_interval,
        checkpoint_dir=args.checkpoint_dir,
        log_dir=args.log_dir,
        seed=args.seed,
        use_custom_policy=args.custom_policy,
        policy_type=args.policy_type
    )
