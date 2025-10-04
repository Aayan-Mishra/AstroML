"""
Custom Policy Networks for Satellite Control
Domain-specific architectures that leverage orbital mechanics knowledge.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Tuple, Optional


class AttentionBlock(nn.Module):
    """Multi-head attention for neighbor satellites."""
    
    def __init__(self, embed_dim: int, num_heads: int = 4):
        super().__init__()
        self.attention = nn.MultiheadAttention(embed_dim, num_heads, batch_first=True)
        self.norm = nn.LayerNorm(embed_dim)
        
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: Input tensor [batch, seq_len, embed_dim]
        Returns:
            Attention output [batch, seq_len, embed_dim]
        """
        attn_out, _ = self.attention(x, x, x)
        return self.norm(x + attn_out)


class SpatialEncoder(nn.Module):
    """
    Encodes spatial information (position, velocity) with physics-informed features.
    """
    
    def __init__(self, input_dim: int = 6, hidden_dim: int = 64):
        super().__init__()
        
        self.fc1 = nn.Linear(input_dim, hidden_dim)
        self.fc2 = nn.Linear(hidden_dim, hidden_dim)
        
        # Physics-informed features
        self.orbital_features = nn.Linear(3, 16)  # Compute orbital elements
        
    def forward(self, spatial_state: torch.Tensor) -> torch.Tensor:
        """
        Args:
            spatial_state: [batch, 6] - position (3) + velocity (3)
        Returns:
            Encoded features [batch, hidden_dim]
        """
        # Standard encoding
        x = F.relu(self.fc1(spatial_state))
        x = F.relu(self.fc2(x))
        
        # Add physics-informed features
        position = spatial_state[:, :3]
        velocity = spatial_state[:, 3:6]
        
        # Compute derived features
        r = torch.norm(position, dim=1, keepdim=True)  # Radius
        v = torch.norm(velocity, dim=1, keepdim=True)  # Speed
        
        # Specific energy (approximation)
        mu = 3.986e14  # Earth's gravitational parameter
        energy = 0.5 * v**2 - mu / (r + 1e-6)
        
        orbital_info = torch.cat([r, v, energy], dim=1)
        orbital_features = F.relu(self.orbital_features(orbital_info))
        
        # Combine
        return torch.cat([x, orbital_features], dim=1)


class NeighborEncoder(nn.Module):
    """
    Encodes neighbor satellite information using attention mechanism.
    """
    
    def __init__(self, neighbor_dim: int = 8, hidden_dim: int = 64):
        super().__init__()
        
        self.neighbor_embed = nn.Linear(4, hidden_dim)  # Per neighbor: rel_pos(3) + dist(1)
        self.attention = AttentionBlock(hidden_dim, num_heads=4)
        self.output_proj = nn.Linear(hidden_dim, hidden_dim)
        
    def forward(self, neighbor_state: torch.Tensor) -> torch.Tensor:
        """
        Args:
            neighbor_state: [batch, 8] - 2 neighbors × 4 features each
        Returns:
            Encoded neighbor features [batch, hidden_dim]
        """
        batch_size = neighbor_state.shape[0]
        
        # Reshape to [batch, 2, 4] for 2 neighbors
        neighbors = neighbor_state.view(batch_size, 2, 4)
        
        # Embed each neighbor
        neighbor_embeds = F.relu(self.neighbor_embed(neighbors))  # [batch, 2, hidden_dim]
        
        # Apply attention
        attended = self.attention(neighbor_embeds)  # [batch, 2, hidden_dim]
        
        # Aggregate (mean pooling)
        aggregated = attended.mean(dim=1)  # [batch, hidden_dim]
        
        return F.relu(self.output_proj(aggregated))


class SatelliteCustomPolicy(nn.Module):
    """
    Custom policy network for satellite control.
    
    Architecture:
    1. Separate encoders for different state components
    2. Attention mechanism for neighbor information
    3. Physics-informed features
    4. Residual connections
    """
    
    def __init__(
        self,
        state_dim: int = 16,
        action_dim: int = 4,
        hidden_dim: int = 256,
        use_attention: bool = True
    ):
        super().__init__()
        
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.use_attention = use_attention
        
        # Separate encoders for different state components
        self.spatial_encoder = SpatialEncoder(input_dim=6, hidden_dim=64)  # pos + vel
        self.scalar_encoder = nn.Linear(2, 32)  # fuel + task_progress
        
        if use_attention:
            self.neighbor_encoder = NeighborEncoder(neighbor_dim=8, hidden_dim=64)
            total_encoded_dim = 64 + 16 + 32 + 64  # spatial + orbital + scalar + neighbor
        else:
            self.neighbor_simple = nn.Linear(8, 64)
            total_encoded_dim = 64 + 16 + 32 + 64
        
        # Fusion network
        self.fusion = nn.Sequential(
            nn.Linear(total_encoded_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.ReLU()
        )
        
        # Actor head (policy)
        self.actor_mean = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, action_dim),
            nn.Tanh()  # Bounded actions
        )
        
        # Log std for action distribution (learnable parameter)
        self.actor_log_std = nn.Parameter(torch.zeros(1, action_dim))
        
        # Critic head (value function)
        self.critic = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1)
        )
        
        # Initialize weights
        self._initialize_weights()
    
    def _initialize_weights(self):
        """Initialize network weights for stable training."""
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.orthogonal_(m.weight, gain=np.sqrt(2))
                if m.bias is not None:
                    nn.init.constant_(m.bias, 0.0)
    
    def forward(self, state: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Forward pass through the network.
        
        Args:
            state: [batch, 16] - full observation
                - position: [0:3]
                - velocity: [3:6]
                - fuel: [6]
                - task_progress: [7]
                - neighbors: [8:16]
        
        Returns:
            action_mean: [batch, action_dim]
            action_log_std: [batch, action_dim]
            value: [batch, 1]
        """
        batch_size = state.shape[0]
        
        # Decompose state
        spatial_state = state[:, :6]  # position + velocity
        scalar_state = state[:, 6:8]  # fuel + task_progress
        neighbor_state = state[:, 8:16]  # neighbor info
        
        # Encode each component
        spatial_features = self.spatial_encoder(spatial_state)  # [batch, 80]
        scalar_features = F.relu(self.scalar_encoder(scalar_state))  # [batch, 32]
        
        if self.use_attention:
            neighbor_features = self.neighbor_encoder(neighbor_state)  # [batch, 64]
        else:
            neighbor_features = F.relu(self.neighbor_simple(neighbor_state))  # [batch, 64]
        
        # Fuse all features
        fused_features = torch.cat([
            spatial_features,
            scalar_features,
            neighbor_features
        ], dim=1)
        
        features = self.fusion(fused_features)
        
        # Actor output
        action_mean = self.actor_mean(features)
        action_log_std = self.actor_log_std.expand_as(action_mean)
        
        # Critic output
        value = self.critic(features)
        
        return action_mean, action_log_std, value
    
    def get_action_distribution(self, state: torch.Tensor):
        """Get action distribution for given state."""
        action_mean, action_log_std, _ = self.forward(state)
        action_std = torch.exp(action_log_std)
        return torch.distributions.Normal(action_mean, action_std)
    
    def get_value(self, state: torch.Tensor) -> torch.Tensor:
        """
        Get value estimate for given state.
        
        Args:
            state: State tensor [batch, state_dim]
            
        Returns:
            value: Value estimate [batch, 1]
        """
        _, _, value = self.forward(state)
        return value
    
    def evaluate_actions(
        self,
        states: torch.Tensor,
        actions: torch.Tensor
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Evaluate actions for PPO update.
        
        Returns:
            log_probs: Log probabilities of actions
            values: State values
            entropy: Action distribution entropy
        """
        action_mean, action_log_std, values = self.forward(states)
        action_std = torch.exp(action_log_std)
        
        dist = torch.distributions.Normal(action_mean, action_std)
        log_probs = dist.log_prob(actions).sum(dim=-1, keepdim=True)
        entropy = dist.entropy().sum(dim=-1, keepdim=True)
        
        return log_probs, values, entropy


class HierarchicalPolicy(nn.Module):
    """
    Hierarchical policy with high-level strategy and low-level control.
    
    High-level: Decides mission objectives (coverage, fuel conservation, avoidance)
    Low-level: Executes thrust commands to achieve objectives
    """
    
    def __init__(
        self,
        state_dim: int = 16,
        action_dim: int = 4,
        hidden_dim: int = 256,
        num_strategies: int = 3
    ):
        super().__init__()
        
        self.num_strategies = num_strategies
        
        # High-level policy (strategy selector)
        self.high_level = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, num_strategies)
        )
        
        # Low-level policies (one per strategy)
        self.low_level_policies = nn.ModuleList([
            SatelliteCustomPolicy(state_dim, action_dim, hidden_dim // 2, use_attention=False)
            for _ in range(num_strategies)
        ])
        
        # Value function
        self.critic = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1)
        )
    
    def forward(self, state: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Forward pass through hierarchical policy.
        
        Returns:
            action_mean, action_log_std, value
        """
        # High-level strategy selection
        strategy_logits = self.high_level(state)
        strategy_dist = torch.distributions.Categorical(logits=strategy_logits)
        strategy = strategy_dist.sample()
        
        # Low-level action for selected strategy
        batch_size = state.shape[0]
        action_means = []
        action_log_stds = []
        
        for i in range(batch_size):
            strat_idx = strategy[i].item()
            policy = self.low_level_policies[strat_idx]
            action_mean, action_log_std, _ = policy(state[i:i+1])
            action_means.append(action_mean)
            action_log_stds.append(action_log_std)
        
        action_mean = torch.cat(action_means, dim=0)
        action_log_std = torch.cat(action_log_stds, dim=0)
        
        # Value function
        value = self.critic(state)
        
        return action_mean, action_log_std, value


def create_custom_policy(
    policy_type: str = "custom",
    state_dim: int = 16,
    action_dim: int = 4,
    hidden_dim: int = 256
) -> nn.Module:
    """
    Factory function to create custom policies.
    
    Args:
        policy_type: Type of policy ("custom", "hierarchical", "attention")
        state_dim: State dimension
        action_dim: Action dimension
        hidden_dim: Hidden layer dimension
        
    Returns:
        Policy network
    """
    if policy_type == "custom":
        return SatelliteCustomPolicy(state_dim, action_dim, hidden_dim, use_attention=True)
    elif policy_type == "hierarchical":
        return HierarchicalPolicy(state_dim, action_dim, hidden_dim)
    elif policy_type == "simple":
        return SatelliteCustomPolicy(state_dim, action_dim, hidden_dim, use_attention=False)
    else:
        raise ValueError(f"Unknown policy type: {policy_type}")
