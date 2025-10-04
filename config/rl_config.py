"""
Reinforcement Learning Configuration Module
Defines hyperparameters and settings for RL algorithms.
"""

from dataclasses import dataclass
from typing import Tuple, Optional
import torch


@dataclass
class PPOConfig:
    """Configuration for Proximal Policy Optimization."""
    
    # Network Architecture
    hidden_sizes: Tuple[int, ...] = (256, 256, 128)
    activation: str = "tanh"  # relu, tanh, elu
    
    # Training Parameters
    learning_rate: float = 1e-4  # Reduced from 3e-4 for stability
    gamma: float = 0.99  # discount factor
    gae_lambda: float = 0.95  # GAE parameter
    clip_epsilon: float = 0.2  # PPO clipping parameter
    
    # Optimization
    batch_size: int = 256
    n_epochs: int = 10  # epochs per update
    max_grad_norm: float = 0.5  # gradient clipping
    
    # Experience Collection
    n_steps: int = 2048  # steps before update
    n_envs: int = 1  # parallel environments
    
    # Entropy Regularization
    ent_coef: float = 0.01  # entropy coefficient
    vf_coef: float = 0.5  # value function coefficient
    
    # Target KL (early stopping)
    target_kl: Optional[float] = 0.01
    
    def __post_init__(self):
        """Validate PPO parameters."""
        assert 0 < self.gamma <= 1, "Gamma must be in (0, 1]"
        assert 0 < self.gae_lambda <= 1, "GAE lambda must be in (0, 1]"
        assert self.clip_epsilon > 0, "Clip epsilon must be positive"


@dataclass
class DDPGConfig:
    """Configuration for Deep Deterministic Policy Gradient."""
    
    # Network Architecture
    actor_hidden_sizes: Tuple[int, ...] = (256, 256)
    critic_hidden_sizes: Tuple[int, ...] = (256, 256, 128)
    activation: str = "relu"
    
    # Training Parameters
    actor_learning_rate: float = 1e-4
    critic_learning_rate: float = 1e-3
    gamma: float = 0.99
    tau: float = 0.005  # soft update coefficient
    
    # Replay Buffer
    buffer_size: int = 1_000_000
    batch_size: int = 256
    warmup_steps: int = 10_000  # random actions before training
    
    # Exploration Noise
    noise_type: str = "ou"  # ornstein-uhlenbeck or normal
    noise_std: float = 0.1
    noise_clip: float = 0.5
    
    # Training Schedule
    train_freq: int = 1  # update every N steps
    gradient_steps: int = 1  # gradient steps per update
    
    def __post_init__(self):
        """Validate DDPG parameters."""
        assert 0 < self.gamma <= 1, "Gamma must be in (0, 1]"
        assert 0 < self.tau <= 1, "Tau must be in (0, 1]"


@dataclass
class MARLConfig:
    """Configuration for Multi-Agent Reinforcement Learning."""
    
    # MARL Algorithm
    algorithm: str = "maddpg"  # maddpg, qmix, coma
    
    # Communication
    comm_enabled: bool = True
    comm_channel_size: int = 32
    comm_range: float = 5000_000.0  # meters
    
    # Centralized Training
    centralized_critic: bool = True
    share_observations: bool = True
    
    # Coordination
    coordination_graph: bool = True  # use GNN for coordination
    attention_heads: int = 4
    
    # Training Parameters
    learning_rate: float = 1e-4
    gamma: float = 0.99
    tau: float = 0.01
    
    # Experience Replay
    buffer_size: int = 1_000_000
    batch_size: int = 256
    
    def __post_init__(self):
        """Validate MARL parameters."""
        assert self.algorithm in ["maddpg", "qmix", "coma"], "Unknown MARL algorithm"


@dataclass
class RLConfig:
    """Master configuration for reinforcement learning."""
    
    # Algorithm Selection
    algorithm: str = "ppo"  # ppo, ddpg, marl
    
    # State/Action Spaces
    state_dim: int = 16  # [pos(3), vel(3), fuel(1), task(1), neighbors(8)]
    action_dim: int = 4  # [thrust_x, thrust_y, thrust_z, task_selection]
    action_bound: float = 1.0  # normalized action space [-1, 1]
    
    # Training Settings
    total_timesteps: int = 1_000_000
    eval_frequency: int = 10_000  # evaluate every N steps
    save_frequency: int = 50_000  # save model every N steps
    log_frequency: int = 1000  # log metrics every N steps
    
    # Device
    device: str = "cuda" if torch.cuda.is_available() else "cpu"
    seed: Optional[int] = 42
    
    # Curriculum Learning
    curriculum_enabled: bool = True
    curriculum_stages: Tuple[int, ...] = (100_000, 300_000, 600_000)
    difficulty_increase_rate: float = 0.1
    
    # Reward Scaling
    reward_scale: float = 1.0
    reward_clip: Optional[float] = 10.0
    normalize_rewards: bool = True
    
    # Exploration
    exploration_fraction: float = 0.1  # fraction of training for exploration
    exploration_initial_eps: float = 1.0
    exploration_final_eps: float = 0.05
    
    # Model Checkpointing
    checkpoint_dir: str = "./checkpoints"
    best_model_save_path: str = "./models/best_model"
    
    # TensorBoard Logging
    tensorboard_log: str = "./logs"
    log_name: str = "astroml_run"
    
    # Sub-configs (using default_factory for mutable defaults)
    ppo: PPOConfig = None
    ddpg: DDPGConfig = None
    marl: MARLConfig = None
    
    def __post_init__(self):
        """Validate RL configuration."""
        # Initialize sub-configs if None
        if self.ppo is None:
            self.ppo = PPOConfig()
        if self.ddpg is None:
            self.ddpg = DDPGConfig()
        if self.marl is None:
            self.marl = MARLConfig()
        
        assert self.algorithm in ["ppo", "ddpg", "marl"], "Unknown RL algorithm"
        assert self.state_dim > 0, "State dimension must be positive"
        assert self.action_dim > 0, "Action dimension must be positive"
    
    def get_algo_config(self):
        """Get algorithm-specific configuration."""
        if self.algorithm == "ppo":
            return self.ppo
        elif self.algorithm == "ddpg":
            return self.ddpg
        elif self.algorithm == "marl":
            return self.marl
        else:
            raise ValueError(f"Unknown algorithm: {self.algorithm}")


@dataclass
class RewardConfig:
    """Configuration for multi-objective reward function."""
    
    # Reward Weights
    coverage_weight: float = 1.0
    fuel_efficiency_weight: float = 0.8
    collision_avoidance_weight: float = 2.0  # high penalty for collisions
    task_completion_weight: float = 1.2
    communication_weight: float = 0.6
    
    # Reward Shaping
    dense_rewards: bool = True  # use dense vs sparse rewards
    potential_based_shaping: bool = True  # use potential-based reward shaping
    
    # Penalties
    collision_penalty: float = -100.0
    fuel_depletion_penalty: float = -50.0
    out_of_bounds_penalty: float = -75.0
    task_failure_penalty: float = -10.0
    
    # Bonuses
    task_completion_bonus: float = 20.0
    full_coverage_bonus: float = 50.0
    fuel_efficiency_bonus: float = 10.0
    
    # Normalization
    normalize_rewards: bool = True
    reward_clip_min: float = -100.0
    reward_clip_max: float = 100.0
    
    def __post_init__(self):
        """Validate reward configuration."""
        assert all(w >= 0 for w in [
            self.coverage_weight,
            self.fuel_efficiency_weight,
            self.collision_avoidance_weight,
            self.task_completion_weight,
            self.communication_weight
        ]), "Reward weights must be non-negative"


# Global configuration instances
RL_CONFIG = RLConfig()
REWARD_CONFIG = RewardConfig()


def get_rl_config() -> RLConfig:
    """Get default RL configuration."""
    return RL_CONFIG


def get_reward_config() -> RewardConfig:
    """Get default reward configuration."""
    return REWARD_CONFIG
