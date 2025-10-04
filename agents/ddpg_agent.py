"""
DDPG Agent Implementation
Deep Deterministic Policy Gradient for satellite control.
"""

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from typing import Dict, Any
from agents.satellite_agent import BaseSatelliteAgent, ReplayBuffer
from config.rl_config import DDPGConfig


class Actor(nn.Module):
    """Actor network for DDPG (deterministic policy)."""
    
    def __init__(self, state_dim: int, action_dim: int, hidden_sizes: tuple):
        """Initialize actor network."""
        super().__init__()
        
        layers = []
        in_dim = state_dim
        for hidden_dim in hidden_sizes:
            layers.extend([
                nn.Linear(in_dim, hidden_dim),
                nn.ReLU(),
                nn.LayerNorm(hidden_dim)
            ])
            in_dim = hidden_dim
        
        layers.extend([
            nn.Linear(in_dim, action_dim),
            nn.Tanh()  # Bounded actions
        ])
        
        self.network = nn.Sequential(*layers)
        self._init_weights()
    
    def _init_weights(self):
        """Initialize weights."""
        for module in self.network.modules():
            if isinstance(module, nn.Linear):
                nn.init.orthogonal_(module.weight, gain=np.sqrt(2))
                nn.init.constant_(module.bias, 0.0)
    
    def forward(self, state: torch.Tensor) -> torch.Tensor:
        """Forward pass."""
        return self.network(state)


class Critic(nn.Module):
    """Critic network for DDPG (Q-function)."""
    
    def __init__(self, state_dim: int, action_dim: int, hidden_sizes: tuple):
        """Initialize critic network."""
        super().__init__()
        
        layers = []
        in_dim = state_dim + action_dim
        for hidden_dim in hidden_sizes:
            layers.extend([
                nn.Linear(in_dim, hidden_dim),
                nn.ReLU(),
                nn.LayerNorm(hidden_dim)
            ])
            in_dim = hidden_dim
        
        layers.append(nn.Linear(in_dim, 1))
        
        self.network = nn.Sequential(*layers)
        self._init_weights()
    
    def _init_weights(self):
        """Initialize weights."""
        for module in self.network.modules():
            if isinstance(module, nn.Linear):
                nn.init.orthogonal_(module.weight, gain=np.sqrt(2))
                nn.init.constant_(module.bias, 0.0)
    
    def forward(self, state: torch.Tensor, action: torch.Tensor) -> torch.Tensor:
        """Forward pass."""
        x = torch.cat([state, action], dim=-1)
        return self.network(x)


class OUNoise:
    """Ornstein-Uhlenbeck process for action exploration."""
    
    def __init__(self, action_dim: int, mu: float = 0.0, theta: float = 0.15, sigma: float = 0.2):
        """Initialize OU noise process."""
        self.action_dim = action_dim
        self.mu = mu
        self.theta = theta
        self.sigma = sigma
        self.state = np.ones(action_dim) * mu
    
    def reset(self):
        """Reset noise state."""
        self.state = np.ones(self.action_dim) * self.mu
    
    def sample(self) -> np.ndarray:
        """Sample noise."""
        dx = self.theta * (self.mu - self.state) + self.sigma * np.random.randn(self.action_dim)
        self.state += dx
        return self.state


class DDPGAgent(BaseSatelliteAgent):
    """
    DDPG-based satellite agent for continuous control.
    Implements off-policy learning with deterministic policy.
    """
    
    def __init__(
        self,
        satellite_id: int,
        state_dim: int,
        action_dim: int,
        config: DDPGConfig
    ):
        """
        Initialize DDPG agent.
        
        Args:
            satellite_id: Unique satellite ID
            state_dim: State space dimension
            action_dim: Action space dimension
            config: DDPG configuration
        """
        super().__init__(satellite_id, state_dim, action_dim, config.__dict__)
        
        self.config = config
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Actor networks (policy)
        self.actor = Actor(
            state_dim, action_dim, config.actor_hidden_sizes
        ).to(self.device)
        
        self.actor_target = Actor(
            state_dim, action_dim, config.actor_hidden_sizes
        ).to(self.device)
        self.actor_target.load_state_dict(self.actor.state_dict())
        
        # Critic networks (Q-function)
        self.critic = Critic(
            state_dim, action_dim, config.critic_hidden_sizes
        ).to(self.device)
        
        self.critic_target = Critic(
            state_dim, action_dim, config.critic_hidden_sizes
        ).to(self.device)
        self.critic_target.load_state_dict(self.critic.state_dict())
        
        # Optimizers
        self.actor_optimizer = optim.Adam(
            self.actor.parameters(),
            lr=config.actor_learning_rate
        )
        self.critic_optimizer = optim.Adam(
            self.critic.parameters(),
            lr=config.critic_learning_rate
        )
        
        # Replay buffer
        self.buffer = ReplayBuffer(
            capacity=config.buffer_size,
            state_dim=state_dim,
            action_dim=action_dim
        )
        
        # Exploration noise
        if config.noise_type == "ou":
            self.noise = OUNoise(action_dim, sigma=config.noise_std)
        else:
            self.noise = None
        
        self.noise_std = config.noise_std
        self.noise_clip = config.noise_clip
        
        # Training statistics
        self.updates = 0
    
    def select_action(
        self,
        state: np.ndarray,
        deterministic: bool = False
    ) -> np.ndarray:
        """
        Select action using actor network.
        
        Args:
            state: Current state
            deterministic: Whether to add exploration noise
            
        Returns:
            Action vector
        """
        state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            action = self.actor(state_tensor).cpu().numpy()[0]
        
        # Add exploration noise
        if not deterministic and self.training:
            if self.total_steps < self.config.warmup_steps:
                # Random exploration during warmup
                action = np.random.uniform(-1, 1, size=self.action_dim)
            else:
                # Add OU noise or Gaussian noise
                if self.noise is not None:
                    noise = self.noise.sample()
                else:
                    noise = np.random.normal(0, self.noise_std, size=self.action_dim)
                
                noise = np.clip(noise, -self.noise_clip, self.noise_clip)
                action = np.clip(action + noise, -1, 1)
        
        self.total_steps += 1
        
        return action
    
    def store_transition(
        self,
        state: np.ndarray,
        action: np.ndarray,
        reward: float,
        next_state: np.ndarray,
        done: bool
    ):
        """Store transition in replay buffer."""
        self.buffer.add(state, action, reward, next_state, done)
        self.total_reward += reward
    
    def update(
        self,
        state: np.ndarray,
        action: np.ndarray,
        reward: float,
        next_state: np.ndarray,
        done: bool
    ) -> Dict[str, float]:
        """
        Update actor and critic networks.
        
        Returns:
            Training metrics
        """
        # Store transition
        self.store_transition(state, action, reward, next_state, done)
        
        # Don't update during warmup
        if self.total_steps < self.config.warmup_steps:
            return {}
        
        # Don't update if not enough samples
        if len(self.buffer) < self.config.batch_size:
            return {}
        
        # Update every train_freq steps
        if self.total_steps % self.config.train_freq != 0:
            return {}
        
        metrics = {}
        
        for _ in range(self.config.gradient_steps):
            # Sample batch
            batch_states, batch_actions, batch_rewards, batch_next_states, batch_dones = \
                self.buffer.sample(self.config.batch_size)
            
            # Convert to tensors
            states = torch.FloatTensor(batch_states).to(self.device)
            actions = torch.FloatTensor(batch_actions).to(self.device)
            rewards = torch.FloatTensor(batch_rewards).unsqueeze(1).to(self.device)
            next_states = torch.FloatTensor(batch_next_states).to(self.device)
            dones = torch.FloatTensor(batch_dones).unsqueeze(1).to(self.device)
            
            # Update critic
            with torch.no_grad():
                next_actions = self.actor_target(next_states)
                target_q = self.critic_target(next_states, next_actions)
                target_q = rewards + (1 - dones) * self.config.gamma * target_q
            
            current_q = self.critic(states, actions)
            critic_loss = nn.functional.mse_loss(current_q, target_q)
            
            self.critic_optimizer.zero_grad()
            critic_loss.backward()
            self.critic_optimizer.step()
            
            # Update actor
            actor_loss = -self.critic(states, self.actor(states)).mean()
            
            self.actor_optimizer.zero_grad()
            actor_loss.backward()
            self.actor_optimizer.step()
            
            # Soft update target networks
            self._soft_update(self.actor, self.actor_target)
            self._soft_update(self.critic, self.critic_target)
            
            metrics['critic_loss'] = critic_loss.item()
            metrics['actor_loss'] = actor_loss.item()
        
        self.updates += 1
        return metrics
    
    def _soft_update(self, source: nn.Module, target: nn.Module):
        """Soft update of target network."""
        for param, target_param in zip(source.parameters(), target.parameters()):
            target_param.data.copy_(
                self.config.tau * param.data + (1 - self.config.tau) * target_param.data
            )
    
    def reset(self):
        """Reset agent for new episode."""
        super().reset()
        if self.noise is not None:
            self.noise.reset()
    
    def save(self, path: str):
        """Save agent to file."""
        torch.save({
            'actor_state_dict': self.actor.state_dict(),
            'actor_target_state_dict': self.actor_target.state_dict(),
            'critic_state_dict': self.critic.state_dict(),
            'critic_target_state_dict': self.critic_target.state_dict(),
            'actor_optimizer_state_dict': self.actor_optimizer.state_dict(),
            'critic_optimizer_state_dict': self.critic_optimizer.state_dict(),
            'total_steps': self.total_steps,
            'total_episodes': self.total_episodes,
            'total_reward': self.total_reward,
            'updates': self.updates
        }, path)
        print(f"DDPG Agent {self.satellite_id} saved to {path}")
    
    def load(self, path: str):
        """Load agent from file."""
        checkpoint = torch.load(path, map_location=self.device)
        self.actor.load_state_dict(checkpoint['actor_state_dict'])
        self.actor_target.load_state_dict(checkpoint['actor_target_state_dict'])
        self.critic.load_state_dict(checkpoint['critic_state_dict'])
        self.critic_target.load_state_dict(checkpoint['critic_target_state_dict'])
        self.actor_optimizer.load_state_dict(checkpoint['actor_optimizer_state_dict'])
        self.critic_optimizer.load_state_dict(checkpoint['critic_optimizer_state_dict'])
        self.total_steps = checkpoint.get('total_steps', 0)
        self.total_episodes = checkpoint.get('total_episodes', 0)
        self.total_reward = checkpoint.get('total_reward', 0.0)
        self.updates = checkpoint.get('updates', 0)
        print(f"DDPG Agent {self.satellite_id} loaded from {path}")
