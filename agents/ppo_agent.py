"""
PPO Agent Implementation
Proximal Policy Optimization for satellite control.
"""

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from typing import Dict, Any, Tuple, Optional
from agents.satellite_agent import BaseSatelliteAgent, ActorCriticNetwork, RolloutBuffer
from agents.custom_policy import create_custom_policy
from config.rl_config import PPOConfig


class PPOAgent(BaseSatelliteAgent):
    """
    PPO-based satellite agent with continuous action space.
    Implements on-policy learning with clipped surrogate objective.
    """
    
    def __init__(
        self,
        satellite_id: int,
        state_dim: int,
        action_dim: int,
        config: PPOConfig,
        use_custom_policy: bool = True,
        policy_type: str = "custom"
    ):
        """
        Initialize PPO agent.
        
        Args:
            satellite_id: Unique satellite ID
            state_dim: State space dimension
            action_dim: Action space dimension
            config: PPO configuration
            use_custom_policy: Whether to use custom domain-specific policy
            policy_type: Type of custom policy ("custom", "hierarchical", "simple")
        """
        super().__init__(satellite_id, state_dim, action_dim, config.__dict__)
        
        self.config = config
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Actor-Critic network
        if use_custom_policy:
            print(f"Using custom policy: {policy_type}")
            self.policy = create_custom_policy(
                policy_type=policy_type,
                state_dim=state_dim,
                action_dim=action_dim,
                hidden_dim=config.hidden_sizes[0] if config.hidden_sizes else 256
            ).to(self.device)
        else:
            self.policy = ActorCriticNetwork(
                state_dim=state_dim,
                action_dim=action_dim,
                hidden_sizes=config.hidden_sizes,
                activation=config.activation
            ).to(self.device)
        
        # Optimizer
        self.optimizer = optim.Adam(
            self.policy.parameters(),
            lr=config.learning_rate
        )
        
        # Rollout buffer
        self.buffer = RolloutBuffer(
            capacity=config.n_steps,
            state_dim=state_dim,
            action_dim=action_dim
        )
        
        # Training statistics
        self.updates = 0
    
    def select_action(
        self,
        state: np.ndarray,
        deterministic: bool = False
    ) -> Tuple[np.ndarray, float, float]:
        """
        Select action using current policy.
        
        Args:
            state: Current state
            deterministic: Use mean action (no sampling)
            
        Returns:
            (action, log_prob, value)
        """
        state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            if deterministic:
                action_mean, _, value = self.policy(state_tensor)
                action = action_mean
                log_prob = 0.0
            else:
                dist = self.policy.get_action_distribution(state_tensor)
                action = dist.sample()
                log_prob = dist.log_prob(action).sum(dim=-1)
                value = self.policy.get_value(state_tensor)
            
            action = action.cpu().numpy()[0]
            log_prob = log_prob.item() if not deterministic else 0.0
            value = value.item()
        
        self.total_steps += 1
        
        return action, log_prob, value
    
    def store_transition(
        self,
        state: np.ndarray,
        action: np.ndarray,
        reward: float,
        value: float,
        log_prob: float,
        done: bool
    ):
        """Store transition in rollout buffer."""
        self.buffer.add(state, action, reward, value, log_prob, done)
        self.total_reward += reward
    
    def update(
        self,
        state: np.ndarray = None,
        action: np.ndarray = None,
        reward: float = None,
        next_state: np.ndarray = None,
        done: bool = None
    ) -> Dict[str, float]:
        """
        Update policy using collected rollouts.
        
        Returns:
            Training metrics
        """
        if len(self.buffer) < self.config.n_steps:
            return {}
        
        # Get rollout data
        states, actions, rewards, values, old_log_probs, dones = self.buffer.get()
        
        # Convert to tensors
        states = torch.FloatTensor(states).to(self.device)
        actions = torch.FloatTensor(actions).to(self.device)
        old_log_probs = torch.FloatTensor(old_log_probs).to(self.device)
        
        # Compute advantages using GAE
        advantages, returns = self._compute_gae(rewards, values, dones)
        advantages = torch.FloatTensor(advantages).to(self.device)
        returns = torch.FloatTensor(returns).to(self.device)
        
        # Normalize advantages
        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)
        
        # PPO update
        metrics = {}
        for epoch in range(self.config.n_epochs):
            # Create mini-batches
            indices = np.arange(len(states))
            np.random.shuffle(indices)
            
            for start in range(0, len(states), self.config.batch_size):
                end = start + self.config.batch_size
                batch_indices = indices[start:end]
                
                # Get batch
                batch_states = states[batch_indices]
                batch_actions = actions[batch_indices]
                batch_old_log_probs = old_log_probs[batch_indices]
                batch_advantages = advantages[batch_indices]
                batch_returns = returns[batch_indices]
                
                # Evaluate actions
                log_probs, values, entropy = self.policy.evaluate_actions(
                    batch_states, batch_actions
                )
                
                # Compute ratios
                ratios = torch.exp(log_probs - batch_old_log_probs)
                
                # Clipped surrogate loss
                surr1 = ratios * batch_advantages
                surr2 = torch.clamp(
                    ratios,
                    1.0 - self.config.clip_epsilon,
                    1.0 + self.config.clip_epsilon
                ) * batch_advantages
                policy_loss = -torch.min(surr1, surr2).mean()
                
                # Value loss - ensure shapes match
                values_flat = values.squeeze(-1) if values.dim() > 1 else values
                value_loss = nn.functional.mse_loss(values_flat, batch_returns)
                
                # Entropy bonus
                entropy_loss = -entropy.mean()
                
                # Total loss
                loss = (
                    policy_loss +
                    self.config.vf_coef * value_loss +
                    self.config.ent_coef * entropy_loss
                )
                
                # Optimize
                self.optimizer.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(
                    self.policy.parameters(),
                    self.config.max_grad_norm
                )
                self.optimizer.step()
                
                # Store metrics
                metrics['policy_loss'] = policy_loss.item()
                metrics['value_loss'] = value_loss.item()
                metrics['entropy'] = -entropy_loss.item()
                metrics['approx_kl'] = ((ratios - 1.0) - log_probs + batch_old_log_probs).mean().item()
            
            # Early stopping based on KL divergence
            if self.config.target_kl is not None:
                if metrics.get('approx_kl', 0) > self.config.target_kl:
                    break
        
        self.updates += 1
        return metrics
    
    def _compute_gae(
        self,
        rewards: np.ndarray,
        values: np.ndarray,
        dones: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Compute Generalized Advantage Estimation.
        
        Args:
            rewards: Reward sequence
            values: Value estimates
            dones: Done flags
            
        Returns:
            (advantages, returns)
        """
        advantages = np.zeros_like(rewards)
        last_gae = 0.0
        
        for t in reversed(range(len(rewards))):
            if t == len(rewards) - 1:
                next_value = 0.0
            else:
                next_value = values[t + 1]
            
            delta = rewards[t] + self.config.gamma * next_value * (1 - dones[t]) - values[t]
            last_gae = delta + self.config.gamma * self.config.gae_lambda * (1 - dones[t]) * last_gae
            advantages[t] = last_gae
        
        returns = advantages + values
        
        return advantages, returns
    
    def save(self, path: str):
        """Save agent to file."""
        torch.save({
            'policy_state_dict': self.policy.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'total_steps': self.total_steps,
            'total_episodes': self.total_episodes,
            'total_reward': self.total_reward,
            'updates': self.updates
        }, path)
        print(f"PPO Agent {self.satellite_id} saved to {path}")
    
    def load(self, path: str):
        """Load agent from file."""
        checkpoint = torch.load(path, map_location=self.device)
        self.policy.load_state_dict(checkpoint['policy_state_dict'])
        self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
        self.total_steps = checkpoint.get('total_steps', 0)
        self.total_episodes = checkpoint.get('total_episodes', 0)
        self.total_reward = checkpoint.get('total_reward', 0.0)
        self.updates = checkpoint.get('updates', 0)
        print(f"PPO Agent {self.satellite_id} loaded from {path}")
