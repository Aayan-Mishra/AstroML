"""
Base Satellite Agent Module
Defines the base RL agent interface for satellite control.
"""

import numpy as np
import torch
import torch.nn as nn
from typing import Dict, Any, Tuple, Optional
from abc import ABC, abstractmethod


class SatelliteState:
    """Represents the complete state of a satellite."""
    
    def __init__(
        self,
        satellite_id: int,
        position: np.ndarray,
        velocity: np.ndarray,
        fuel: float,
        mass: float,
        task_progress: float = 0.0,
        active_task: Optional[str] = None
    ):
        """
        Initialize satellite state.
        
        Args:
            satellite_id: Unique satellite identifier
            position: Position vector [x, y, z] in meters
            velocity: Velocity vector [vx, vy, vz] in m/s
            fuel: Current fuel level (kg)
            mass: Total satellite mass (kg)
            task_progress: Progress on current task (0-1)
            active_task: Current task type
        """
        self.satellite_id = satellite_id
        self.position = np.array(position, dtype=np.float32)
        self.velocity = np.array(velocity, dtype=np.float32)
        self.fuel = fuel
        self.mass = mass
        self.task_progress = task_progress
        self.active_task = active_task
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert state to dictionary."""
        return {
            'satellite_id': self.satellite_id,
            'position': self.position.tolist(),
            'velocity': self.velocity.tolist(),
            'fuel': self.fuel,
            'mass': self.mass,
            'task_progress': self.task_progress,
            'active_task': self.active_task
        }
    
    def to_observation(self, normalize: bool = True) -> np.ndarray:
        """
        Convert state to observation vector for RL agent.
        
        Args:
            normalize: Whether to normalize values
            
        Returns:
            Observation vector
        """
        obs = np.concatenate([
            self.position / 1e6 if normalize else self.position,  # Normalize to ~1
            self.velocity / 1e3 if normalize else self.velocity,  # Normalize to ~1
            [self.fuel / 100.0 if normalize else self.fuel],
            [self.task_progress]
        ])
        
        return obs.astype(np.float32)


class BaseSatelliteAgent(ABC):
    """
    Abstract base class for satellite RL agents.
    Defines the interface for all agent implementations.
    """
    
    def __init__(
        self,
        satellite_id: int,
        state_dim: int,
        action_dim: int,
        config: Dict[str, Any]
    ):
        """
        Initialize base agent.
        
        Args:
            satellite_id: Unique satellite identifier
            state_dim: Dimension of state/observation space
            action_dim: Dimension of action space
            config: Agent configuration dictionary
        """
        self.satellite_id = satellite_id
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.config = config
        
        # Training mode
        self.training = True
        
        # Statistics
        self.total_steps = 0
        self.total_episodes = 0
        self.total_reward = 0.0
    
    @abstractmethod
    def select_action(
        self, 
        state: np.ndarray, 
        deterministic: bool = False
    ) -> np.ndarray:
        """
        Select action given current state.
        
        Args:
            state: Current state observation
            deterministic: Whether to use deterministic policy
            
        Returns:
            Action vector
        """
        pass
    
    @abstractmethod
    def update(
        self,
        state: np.ndarray,
        action: np.ndarray,
        reward: float,
        next_state: np.ndarray,
        done: bool
    ) -> Dict[str, float]:
        """
        Update agent from experience.
        
        Args:
            state: Current state
            action: Action taken
            reward: Reward received
            next_state: Next state
            done: Whether episode ended
            
        Returns:
            Dictionary of training metrics
        """
        pass
    
    @abstractmethod
    def save(self, path: str):
        """Save agent to file."""
        pass
    
    @abstractmethod
    def load(self, path: str):
        """Load agent from file."""
        pass
    
    def set_training(self, mode: bool = True):
        """Set training mode."""
        self.training = mode
    
    def reset(self):
        """Reset agent for new episode."""
        self.total_episodes += 1
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get agent statistics."""
        return {
            'satellite_id': self.satellite_id,
            'total_steps': self.total_steps,
            'total_episodes': self.total_episodes,
            'total_reward': self.total_reward,
            'avg_reward_per_episode': self.total_reward / max(1, self.total_episodes)
        }


class ActorCriticNetwork(nn.Module):
    """
    Actor-Critic neural network for continuous control.
    Shared backbone with separate actor and critic heads.
    """
    
    def __init__(
        self,
        state_dim: int,
        action_dim: int,
        hidden_sizes: Tuple[int, ...] = (256, 256, 128),
        activation: str = "tanh"
    ):
        """
        Initialize Actor-Critic network.
        
        Args:
            state_dim: Dimension of state space
            action_dim: Dimension of action space
            hidden_sizes: Sizes of hidden layers
            activation: Activation function ('relu', 'tanh', 'elu')
        """
        super().__init__()
        
        self.state_dim = state_dim
        self.action_dim = action_dim
        
        # Activation function
        if activation == "relu":
            self.activation = nn.ReLU()
        elif activation == "tanh":
            self.activation = nn.Tanh()
        elif activation == "elu":
            self.activation = nn.ELU()
        else:
            raise ValueError(f"Unknown activation: {activation}")
        
        # Shared feature extractor
        layers = []
        in_dim = state_dim
        for hidden_dim in hidden_sizes[:-1]:
            layers.extend([
                nn.Linear(in_dim, hidden_dim),
                self.activation,
                nn.LayerNorm(hidden_dim)
            ])
            in_dim = hidden_dim
        
        self.shared_net = nn.Sequential(*layers)
        
        # Actor head (policy)
        self.actor_mean = nn.Sequential(
            nn.Linear(in_dim, hidden_sizes[-1]),
            self.activation,
            nn.Linear(hidden_sizes[-1], action_dim),
            nn.Tanh()  # Bounded actions [-1, 1]
        )
        
        self.actor_log_std = nn.Parameter(
            torch.zeros(action_dim) - 0.5
        )
        
        # Critic head (value function)
        self.critic = nn.Sequential(
            nn.Linear(in_dim, hidden_sizes[-1]),
            self.activation,
            nn.Linear(hidden_sizes[-1], 1)
        )
        
        # Initialize weights
        self.apply(self._init_weights)
    
    def _init_weights(self, module):
        """Initialize network weights."""
        if isinstance(module, nn.Linear):
            nn.init.orthogonal_(module.weight, gain=np.sqrt(2))
            nn.init.constant_(module.bias, 0.0)
    
    def forward(self, state: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Forward pass through network.
        
        Args:
            state: State tensor [batch_size, state_dim]
            
        Returns:
            (action_mean, action_log_std, value)
        """
        features = self.shared_net(state)
        
        action_mean = self.actor_mean(features)
        # Clamp action mean to prevent extreme values
        action_mean = torch.clamp(action_mean, -5.0, 5.0)
        action_log_std = self.actor_log_std.expand_as(action_mean)
        # Clamp log std to reasonable range
        action_log_std = torch.clamp(action_log_std, -2.0, 2.0)
        value = self.critic(features)
        
        return action_mean, action_log_std, value
    
    def get_action_distribution(self, state: torch.Tensor):
        """Get action distribution (for sampling)."""
        action_mean, action_log_std, _ = self.forward(state)
        action_std = torch.exp(action_log_std)
        
        return torch.distributions.Normal(action_mean, action_std)
    
    def get_value(self, state: torch.Tensor) -> torch.Tensor:
        """Get state value."""
        features = self.shared_net(state)
        return self.critic(features)
    
    def evaluate_actions(
        self,
        state: torch.Tensor,
        action: torch.Tensor
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Evaluate actions for PPO.
        
        Args:
            state: State tensor
            action: Action tensor
            
        Returns:
            (log_prob, value, entropy)
        """
        action_mean, action_log_std, value = self.forward(state)
        action_std = torch.exp(action_log_std)
        
        dist = torch.distributions.Normal(action_mean, action_std)
        log_prob = dist.log_prob(action).sum(dim=-1)
        entropy = dist.entropy().sum(dim=-1)
        
        return log_prob, value.squeeze(-1), entropy


class ReplayBuffer:
    """
    Experience replay buffer for off-policy algorithms.
    """
    
    def __init__(self, capacity: int, state_dim: int, action_dim: int):
        """
        Initialize replay buffer.
        
        Args:
            capacity: Maximum buffer size
            state_dim: Dimension of state space
            action_dim: Dimension of action space
        """
        self.capacity = capacity
        self.state_dim = state_dim
        self.action_dim = action_dim
        
        self.states = np.zeros((capacity, state_dim), dtype=np.float32)
        self.actions = np.zeros((capacity, action_dim), dtype=np.float32)
        self.rewards = np.zeros(capacity, dtype=np.float32)
        self.next_states = np.zeros((capacity, state_dim), dtype=np.float32)
        self.dones = np.zeros(capacity, dtype=np.float32)
        
        self.position = 0
        self.size = 0
    
    def add(
        self,
        state: np.ndarray,
        action: np.ndarray,
        reward: float,
        next_state: np.ndarray,
        done: bool
    ):
        """Add experience to buffer."""
        self.states[self.position] = state
        self.actions[self.position] = action
        self.rewards[self.position] = reward
        self.next_states[self.position] = next_state
        self.dones[self.position] = float(done)
        
        self.position = (self.position + 1) % self.capacity
        self.size = min(self.size + 1, self.capacity)
    
    def sample(self, batch_size: int) -> Tuple:
        """Sample random batch from buffer."""
        indices = np.random.randint(0, self.size, size=batch_size)
        
        return (
            self.states[indices],
            self.actions[indices],
            self.rewards[indices],
            self.next_states[indices],
            self.dones[indices]
        )
    
    def __len__(self) -> int:
        """Get current buffer size."""
        return self.size


class RolloutBuffer:
    """
    Rollout buffer for on-policy algorithms (PPO).
    """
    
    def __init__(self, capacity: int, state_dim: int, action_dim: int):
        """
        Initialize rollout buffer.
        
        Args:
            capacity: Buffer capacity
            state_dim: State dimension
            action_dim: Action dimension
        """
        self.capacity = capacity
        self.state_dim = state_dim
        self.action_dim = action_dim
        
        self.states = np.zeros((capacity, state_dim), dtype=np.float32)
        self.actions = np.zeros((capacity, action_dim), dtype=np.float32)
        self.rewards = np.zeros(capacity, dtype=np.float32)
        self.values = np.zeros(capacity, dtype=np.float32)
        self.log_probs = np.zeros(capacity, dtype=np.float32)
        self.dones = np.zeros(capacity, dtype=np.float32)
        
        self.position = 0
        self.full = False
    
    def add(
        self,
        state: np.ndarray,
        action: np.ndarray,
        reward: float,
        value: float,
        log_prob: float,
        done: bool
    ):
        """Add experience to buffer."""
        self.states[self.position] = state
        self.actions[self.position] = action
        self.rewards[self.position] = reward
        self.values[self.position] = value
        self.log_probs[self.position] = log_prob
        self.dones[self.position] = float(done)
        
        self.position += 1
        if self.position == self.capacity:
            self.full = True
            self.position = 0
    
    def get(self) -> Tuple:
        """Get all experiences and reset buffer."""
        size = self.capacity if self.full else self.position
        
        data = (
            self.states[:size],
            self.actions[:size],
            self.rewards[:size],
            self.values[:size],
            self.log_probs[:size],
            self.dones[:size]
        )
        
        self.position = 0
        self.full = False
        
        return data
    
    def __len__(self) -> int:
        """Get current buffer size."""
        return self.capacity if self.full else self.position
