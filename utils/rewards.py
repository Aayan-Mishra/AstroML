"""
Multi-Objective Reward Functions Module
Implements sophisticated reward shaping for satellite RL agents.
"""

import numpy as np
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class RewardComponents:
    """Container for individual reward components."""
    coverage: float = 0.0
    fuel_efficiency: float = 0.0
    collision_avoidance: float = 0.0
    task_completion: float = 0.0
    communication: float = 0.0
    total: float = 0.0


class RewardFunction:
    """
    Multi-objective reward function for satellite control.
    Balances coverage, efficiency, safety, and mission objectives.
    """
    
    def __init__(
        self,
        coverage_weight: float = 1.0,
        fuel_weight: float = 0.8,
        collision_weight: float = 2.0,
        task_weight: float = 1.2,
        comm_weight: float = 0.6,
        normalize: bool = True
    ):
        """
        Initialize reward function with weights.
        
        Args:
            coverage_weight: Weight for coverage reward
            fuel_weight: Weight for fuel efficiency
            collision_weight: Weight for collision avoidance
            task_weight: Weight for task completion
            comm_weight: Weight for communication connectivity
            normalize: Whether to normalize rewards
        """
        self.weights = {
            'coverage': coverage_weight,
            'fuel': fuel_weight,
            'collision': collision_weight,
            'task': task_weight,
            'comm': comm_weight
        }
        self.normalize = normalize
        
        # Running statistics for normalization
        self.reward_mean = 0.0
        self.reward_std = 1.0
        self.reward_count = 0
    
    def compute_reward(
        self,
        state: Dict[str, Any],
        action: np.ndarray,
        next_state: Dict[str, Any],
        info: Dict[str, Any]
    ) -> RewardComponents:
        """
        Compute multi-objective reward.
        
        Args:
            state: Current state dictionary
            action: Action taken
            next_state: Next state dictionary
            info: Additional information
            
        Returns:
            RewardComponents with individual and total rewards
        """
        components = RewardComponents()
        
        # 1. Coverage Reward
        components.coverage = self._compute_coverage_reward(state, next_state, info)
        
        # 2. Fuel Efficiency Reward
        components.fuel_efficiency = self._compute_fuel_reward(state, action, next_state)
        
        # 3. Collision Avoidance Reward
        components.collision_avoidance = self._compute_collision_reward(state, next_state, info)
        
        # 4. Task Completion Reward
        components.task_completion = self._compute_task_reward(state, next_state, info)
        
        # 5. Communication Reward
        components.communication = self._compute_comm_reward(state, next_state, info)
        
        # Compute weighted total
        components.total = (
            self.weights['coverage'] * components.coverage +
            self.weights['fuel'] * components.fuel_efficiency +
            self.weights['collision'] * components.collision_avoidance +
            self.weights['task'] * components.task_completion +
            self.weights['comm'] * components.communication
        )
        
        # Normalize if enabled
        if self.normalize:
            components.total = self._normalize_reward(components.total)
        
        return components
    
    def _compute_coverage_reward(
        self,
        state: Dict[str, Any],
        next_state: Dict[str, Any],
        info: Dict[str, Any]
    ) -> float:
        """
        Reward for ground coverage.
        
        Dense reward based on:
        - Coverage percentage (from environment)
        - Target visibility
        - Coverage improvement
        """
        reward = 0.0
        
        # PRIMARY: Direct coverage percentage from environment (FIXED Oct 2025)
        coverage_percent = info.get('coverage', 0.0)  # 0.0 to 1.0
        if coverage_percent > 0:
            # Strong reward for any coverage
            reward += 10.0 * coverage_percent  # 0 to 10 points
            
            # Bonus for high coverage
            if coverage_percent > 0.3:
                reward += 5.0  # Bonus for > 30%
            if coverage_percent > 0.5:
                reward += 10.0  # Big bonus for > 50%
        
        # SECONDARY: Area coverage (legacy, less important now)
        coverage_area = info.get('coverage_area', 0.0)
        max_coverage = info.get('max_coverage_area', 1e7)  # ~10,000 km²
        reward += 0.1 * (coverage_area / max_coverage)  # Small contribution
        
        # Number of targets covered (discrete bonus)
        covered_targets = info.get('covered_targets', 0)
        if covered_targets > 0:
            reward += covered_targets * 0.5  # 0.5 points per target
        
        return reward
    
    def _compute_fuel_reward(
        self,
        state: Dict[str, Any],
        action: np.ndarray,
        next_state: Dict[str, Any]
    ) -> float:
        """
        Reward for fuel efficiency.
        
        Penalizes:
        - High thrust usage
        - Unnecessary maneuvers
        - Low fuel levels
        
        Rewards:
        - Efficient trajectories
        - Fuel conservation
        """
        reward = 0.0
        
        # Penalize thrust magnitude (encourage efficiency)
        thrust_magnitude = np.linalg.norm(action[:3]) if len(action) >= 3 else 0.0
        reward -= 0.1 * thrust_magnitude
        
        # Penalize fuel consumption
        fuel_before = state.get('fuel', 100.0)
        fuel_after = next_state.get('fuel', 100.0)
        fuel_consumed = fuel_before - fuel_after
        reward -= 0.5 * fuel_consumed
        
        # Bonus for maintaining high fuel reserves
        fuel_percentage = fuel_after / 100.0
        if fuel_percentage > 0.5:
            reward += 0.2
        elif fuel_percentage > 0.3:
            reward += 0.1
        
        # Strong penalty for critically low fuel
        if fuel_percentage < 0.2:
            reward -= 5.0
        if fuel_percentage < 0.1:
            reward -= 20.0
        
        return reward
    
    def _compute_collision_reward(
        self,
        state: Dict[str, Any],
        next_state: Dict[str, Any],
        info: Dict[str, Any]
    ) -> float:
        """
        Reward for collision avoidance.
        
        Strong penalties for:
        - Collision events
        - Close approaches
        - High collision risk
        
        Rewards for:
        - Maintaining safe distances
        - Collision avoidance maneuvers
        """
        reward = 0.0
        
        # Severe penalty for actual collision
        if info.get('collision_occurred', False):
            return -100.0
        
        # Check distances to neighbors
        neighbor_distances = info.get('neighbor_distances', [])
        min_safe_distance = info.get('min_safe_distance', 500.0)
        warning_distance = info.get('warning_distance', 1000.0)
        
        for distance in neighbor_distances:
            if distance < min_safe_distance:
                # Critical proximity penalty
                reward -= 50.0 * (1.0 - distance / min_safe_distance)
            elif distance < warning_distance:
                # Warning zone penalty
                reward -= 5.0 * (1.0 - distance / warning_distance)
            elif distance > warning_distance * 2:
                # Bonus for safe separation
                reward += 0.1
        
        # Time to closest approach penalty
        time_to_ca = info.get('time_to_closest_approach', float('inf'))
        min_distance_ca = info.get('min_distance_ca', float('inf'))
        
        if time_to_ca < 60.0 and min_distance_ca < warning_distance:
            # Imminent collision warning
            reward -= 10.0 * (1.0 - time_to_ca / 60.0)
        
        return reward
    
    def _compute_task_reward(
        self,
        state: Dict[str, Any],
        next_state: Dict[str, Any],
        info: Dict[str, Any]
    ) -> float:
        """
        Reward for task completion.
        
        Rewards:
        - Task completion
        - Task progress
        - High-priority tasks
        
        Penalizes:
        - Task failures
        - Timeouts
        """
        reward = 0.0
        
        # Task completion bonus
        tasks_completed = info.get('tasks_completed', 0)
        reward += 10.0 * tasks_completed
        
        # Task progress (dense reward)
        task_progress = next_state.get('task_progress', 0.0) - state.get('task_progress', 0.0)
        reward += 2.0 * task_progress
        
        # Priority multiplier
        task_priority = info.get('task_priority', 1.0)
        reward *= task_priority
        
        # Task failure penalty
        if info.get('task_failed', False):
            reward -= 5.0
        
        # Timeout penalty
        if info.get('task_timeout', False):
            reward -= 3.0
        
        # Efficiency bonus (completing tasks quickly)
        if tasks_completed > 0:
            task_duration = info.get('task_duration', 0.0)
            expected_duration = info.get('expected_task_duration', 300.0)
            if task_duration < expected_duration:
                reward += 2.0
        
        return reward
    
    def _compute_comm_reward(
        self,
        state: Dict[str, Any],
        next_state: Dict[str, Any],
        info: Dict[str, Any]
    ) -> float:
        """
        Reward for maintaining network connectivity.
        
        Rewards:
        - Active communication links
        - Network redundancy
        - Good link quality
        
        Penalizes:
        - Network isolation
        - Link failures
        """
        reward = 0.0
        
        # Number of active links
        num_links = info.get('num_comm_links', 0)
        reward += 0.2 * num_links
        
        # Link quality bonus
        link_qualities = info.get('link_qualities', [])
        avg_quality = np.mean(link_qualities) if len(link_qualities) > 0 else 0.0
        reward += 0.3 * avg_quality
        
        # Network connectivity bonus
        is_connected = info.get('network_connected', False)
        if is_connected:
            reward += 0.5
        else:
            # Penalty for isolation
            reward -= 2.0
        
        # Redundancy bonus (multiple paths to network)
        redundancy_level = info.get('network_redundancy', 0)
        if redundancy_level >= 2:
            reward += 0.5
        
        return reward
    
    def _normalize_reward(self, reward: float) -> float:
        """
        Normalize reward using running statistics.
        
        Args:
            reward: Raw reward value
            
        Returns:
            Normalized reward
        """
        # Update running statistics
        self.reward_count += 1
        delta = reward - self.reward_mean
        self.reward_mean += delta / self.reward_count
        self.reward_std = np.sqrt(
            (self.reward_std ** 2 * (self.reward_count - 1) + delta ** 2) / 
            self.reward_count
        )
        
        # Normalize
        if self.reward_std > 1e-6:
            normalized = (reward - self.reward_mean) / (self.reward_std + 1e-6)
        else:
            normalized = reward
        
        # Clip to reasonable range
        return np.clip(normalized, -10.0, 10.0)
    
    def reset_statistics(self):
        """Reset running statistics for normalization."""
        self.reward_mean = 0.0
        self.reward_std = 1.0
        self.reward_count = 0


class PotentialBasedRewardShaping:
    """
    Potential-based reward shaping for improved learning.
    Maintains optimal policy while providing denser rewards.
    """
    
    def __init__(self, gamma: float = 0.99):
        """
        Initialize potential-based shaping.
        
        Args:
            gamma: Discount factor
        """
        self.gamma = gamma
    
    def compute_potential(self, state: Dict[str, Any]) -> float:
        """
        Compute state potential function.
        
        The potential function estimates how "good" a state is.
        
        Args:
            state: State dictionary
            
        Returns:
            Potential value
        """
        potential = 0.0
        
        # Distance to target
        target_distance = state.get('target_distance', float('inf'))
        if target_distance < float('inf'):
            potential += 1.0 / (1.0 + target_distance / 1000.0)
        
        # Fuel level
        fuel_percentage = state.get('fuel', 50.0) / 100.0
        potential += fuel_percentage
        
        # Task progress
        task_progress = state.get('task_progress', 0.0)
        potential += 2.0 * task_progress
        
        # Network connectivity
        if state.get('network_connected', False):
            potential += 1.0
        
        return potential
    
    def shape_reward(
        self,
        reward: float,
        state: Dict[str, Any],
        next_state: Dict[str, Any]
    ) -> float:
        """
        Apply potential-based reward shaping.
        
        Args:
            reward: Original reward
            state: Current state
            next_state: Next state
            
        Returns:
            Shaped reward
        """
        phi_s = self.compute_potential(state)
        phi_s_next = self.compute_potential(next_state)
        
        shaped_reward = reward + self.gamma * phi_s_next - phi_s
        
        return shaped_reward


class CurriculumRewardScheduler:
    """
    Adjusts reward weights over training for curriculum learning.
    """
    
    def __init__(
        self,
        initial_weights: Dict[str, float],
        final_weights: Dict[str, float],
        transition_steps: int = 500_000
    ):
        """
        Initialize curriculum scheduler.
        
        Args:
            initial_weights: Starting reward weights (easier tasks)
            final_weights: Final reward weights (full difficulty)
            transition_steps: Steps over which to transition
        """
        self.initial_weights = initial_weights
        self.final_weights = final_weights
        self.transition_steps = transition_steps
        self.current_step = 0
    
    def get_current_weights(self) -> Dict[str, float]:
        """Get current reward weights based on training progress."""
        if self.current_step >= self.transition_steps:
            return self.final_weights
        
        # Linear interpolation
        alpha = self.current_step / self.transition_steps
        current_weights = {}
        
        for key in self.initial_weights:
            initial = self.initial_weights[key]
            final = self.final_weights[key]
            current_weights[key] = initial + alpha * (final - initial)
        
        return current_weights
    
    def step(self):
        """Advance curriculum by one step."""
        self.current_step += 1
