"""
Logging and Monitoring Module
Comprehensive logging for training, performance, and system metrics.
"""

import numpy as np
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
import json


@dataclass
class EpisodeMetrics:
    """Metrics collected during a single episode."""
    episode_id: int
    total_reward: float = 0.0
    episode_length: int = 0
    
    # Coverage metrics
    avg_coverage: float = 0.0
    max_coverage: float = 0.0
    targets_observed: int = 0
    
    # Fuel metrics
    total_fuel_consumed: float = 0.0
    avg_fuel_efficiency: float = 0.0
    
    # Safety metrics
    collision_warnings: int = 0
    collision_events: int = 0
    safety_overrides: int = 0
    
    # Task metrics
    tasks_completed: int = 0
    tasks_failed: int = 0
    avg_task_duration: float = 0.0
    
    # Communication metrics
    avg_network_connectivity: float = 0.0
    communication_failures: int = 0
    
    # Training metrics
    policy_loss: float = 0.0
    value_loss: float = 0.0
    entropy: float = 0.0
    
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class PerformanceLogger:
    """
    Logs system performance, training metrics, and operational statistics.
    """
    
    def __init__(self, log_dir: str = "./logs"):
        """
        Initialize performance logger.
        
        Args:
            log_dir: Directory for log files
        """
        self.log_dir = log_dir
        self.episode_history: List[EpisodeMetrics] = []
        self.current_episode: Optional[EpisodeMetrics] = None
        
        # Real-time metrics
        self.step_rewards: List[float] = []
        self.step_actions: List[np.ndarray] = []
        
    def start_episode(self, episode_id: int):
        """Start logging a new episode."""
        self.current_episode = EpisodeMetrics(episode_id=episode_id)
        self.step_rewards.clear()
        self.step_actions.clear()
    
    def log_step(
        self,
        reward: float,
        action: np.ndarray,
        state: Dict[str, Any],
        info: Dict[str, Any]
    ):
        """
        Log a single step.
        
        Args:
            reward: Step reward
            action: Action taken
            state: Current state
            info: Additional info
        """
        if self.current_episode is None:
            return
        
        self.step_rewards.append(reward)
        self.step_actions.append(action)
        
        self.current_episode.total_reward += reward
        self.current_episode.episode_length += 1
        
        # Update metrics from info
        # Use 'coverage' (percentage 0-1) instead of 'coverage_area' (square meters)
        if 'coverage' in info:
            coverage = info['coverage']  # This is the percentage (0-1)
            self.current_episode.avg_coverage += coverage
            self.current_episode.max_coverage = max(
                self.current_episode.max_coverage, 
                coverage
            )
        
        if 'fuel_consumed' in info:
            self.current_episode.total_fuel_consumed += info['fuel_consumed']
        
        if 'collision_warning' in info and info['collision_warning']:
            self.current_episode.collision_warnings += 1
        
        if 'collision_occurred' in info and info['collision_occurred']:
            self.current_episode.collision_events += 1
        
        if 'tasks_completed' in info:
            self.current_episode.tasks_completed += info['tasks_completed']
        
        if 'network_connected' in info:
            connectivity = 1.0 if info['network_connected'] else 0.0
            self.current_episode.avg_network_connectivity += connectivity
    
    def end_episode(self):
        """Finalize current episode logging."""
        if self.current_episode is None:
            return
        
        # Compute averages
        if self.current_episode.episode_length > 0:
            self.current_episode.avg_coverage /= self.current_episode.episode_length
            self.current_episode.avg_network_connectivity /= self.current_episode.episode_length
        
        if self.current_episode.total_fuel_consumed > 0:
            self.current_episode.avg_fuel_efficiency = (
                self.current_episode.total_reward / 
                self.current_episode.total_fuel_consumed
            )
        
        # Store episode
        self.episode_history.append(self.current_episode)
        self.current_episode = None
    
    def log_training_metrics(
        self,
        policy_loss: float,
        value_loss: float,
        entropy: float
    ):
        """
        Log training-specific metrics.
        
        Args:
            policy_loss: Policy network loss
            value_loss: Value network loss
            entropy: Policy entropy
        """
        if self.current_episode:
            self.current_episode.policy_loss = policy_loss
            self.current_episode.value_loss = value_loss
            self.current_episode.entropy = entropy
    
    def get_recent_stats(self, n_episodes: int = 100) -> Dict[str, float]:
        """
        Get statistics from recent episodes.
        
        Args:
            n_episodes: Number of recent episodes to analyze
            
        Returns:
            Dictionary of statistics
        """
        if not self.episode_history:
            return {}
        
        recent = self.episode_history[-n_episodes:]
        
        return {
            'mean_reward': np.mean([e.total_reward for e in recent]),
            'std_reward': np.std([e.total_reward for e in recent]),
            'mean_episode_length': np.mean([e.episode_length for e in recent]),
            'mean_coverage': np.mean([e.avg_coverage for e in recent]),
            'total_collisions': sum(e.collision_events for e in recent),
            'mean_tasks_completed': np.mean([e.tasks_completed for e in recent]),
            'mean_fuel_consumed': np.mean([e.total_fuel_consumed for e in recent]),
            'mean_connectivity': np.mean([e.avg_network_connectivity for e in recent]),
        }
    
    def export_to_json(self, filename: str = "episode_history.json"):
        """Export episode history to JSON."""
        import json
        from dataclasses import asdict
        
        data = [asdict(ep) for ep in self.episode_history]
        
        with open(f"{self.log_dir}/{filename}", 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"Episode history exported to {self.log_dir}/{filename}")
    
    def plot_training_curves(self, save_path: Optional[str] = None):
        """
        Plot training curves.
        
        Args:
            save_path: Optional path to save plot
        """
        import matplotlib.pyplot as plt
        
        if not self.episode_history:
            print("No episode history to plot")
            return
        
        episodes = [e.episode_id for e in self.episode_history]
        rewards = [e.total_reward for e in self.episode_history]
        coverage = [e.avg_coverage for e in self.episode_history]
        collisions = [e.collision_events for e in self.episode_history]
        tasks = [e.tasks_completed for e in self.episode_history]
        
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        
        # Reward curve
        axes[0, 0].plot(episodes, rewards, alpha=0.3, label='Episode Reward')
        axes[0, 0].plot(episodes, self._moving_average(rewards, 50), 
                       label='MA(50)', linewidth=2)
        axes[0, 0].set_xlabel('Episode')
        axes[0, 0].set_ylabel('Total Reward')
        axes[0, 0].set_title('Training Reward')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)
        
        # Coverage curve
        axes[0, 1].plot(episodes, coverage, alpha=0.3)
        axes[0, 1].plot(episodes, self._moving_average(coverage, 50), 
                       linewidth=2)
        axes[0, 1].set_xlabel('Episode')
        axes[0, 1].set_ylabel('Average Coverage')
        axes[0, 1].set_title('Coverage Performance')
        axes[0, 1].grid(True, alpha=0.3)
        
        # Safety (collisions)
        axes[1, 0].plot(episodes, collisions, alpha=0.3)
        axes[1, 0].plot(episodes, self._moving_average(collisions, 50), 
                       linewidth=2)
        axes[1, 0].set_xlabel('Episode')
        axes[1, 0].set_ylabel('Collision Events')
        axes[1, 0].set_title('Safety Performance')
        axes[1, 0].grid(True, alpha=0.3)
        
        # Task completion
        axes[1, 1].plot(episodes, tasks, alpha=0.3)
        axes[1, 1].plot(episodes, self._moving_average(tasks, 50), 
                       linewidth=2)
        axes[1, 1].set_xlabel('Episode')
        axes[1, 1].set_ylabel('Tasks Completed')
        axes[1, 1].set_title('Task Performance')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"Training curves saved to {save_path}")
        else:
            plt.show()
    
    def _moving_average(self, data: List[float], window: int) -> List[float]:
        """Compute moving average."""
        if len(data) < window:
            return data
        
        ma = []
        for i in range(len(data)):
            start = max(0, i - window + 1)
            ma.append(np.mean(data[start:i+1]))
        
        return ma


class TensorBoardLogger:
    """
    TensorBoard integration for real-time monitoring.
    """
    
    def __init__(self, log_dir: str = "./tensorboard_logs"):
        """
        Initialize TensorBoard logger.
        
        Args:
            log_dir: Directory for TensorBoard logs
        """
        try:
            from torch.utils.tensorboard import SummaryWriter
            self.writer = SummaryWriter(log_dir)
            self.enabled = True
        except ImportError:
            print("TensorBoard not available. Install with: pip install tensorboard")
            self.enabled = False
        
        self.global_step = 0
    
    def log_scalar(self, tag: str, value: float, step: Optional[int] = None):
        """Log scalar value."""
        if not self.enabled:
            return
        
        step = step if step is not None else self.global_step
        self.writer.add_scalar(tag, value, step)
    
    def log_scalars(self, tag: str, values: Dict[str, float], step: Optional[int] = None):
        """Log multiple scalar values."""
        if not self.enabled:
            return
        
        step = step if step is not None else self.global_step
        self.writer.add_scalars(tag, values, step)
    
    def log_histogram(self, tag: str, values: np.ndarray, step: Optional[int] = None):
        """Log histogram."""
        if not self.enabled:
            return
        
        step = step if step is not None else self.global_step
        self.writer.add_histogram(tag, values, step)
    
    def log_episode_metrics(self, metrics: EpisodeMetrics):
        """Log episode metrics to TensorBoard."""
        if not self.enabled:
            return
        
        self.log_scalar('Episode/Reward', metrics.total_reward, metrics.episode_id)
        self.log_scalar('Episode/Length', metrics.episode_length, metrics.episode_id)
        self.log_scalar('Episode/Coverage', metrics.avg_coverage, metrics.episode_id)
        self.log_scalar('Episode/Fuel_Consumed', metrics.total_fuel_consumed, metrics.episode_id)
        self.log_scalar('Episode/Tasks_Completed', metrics.tasks_completed, metrics.episode_id)
        self.log_scalar('Episode/Collisions', metrics.collision_events, metrics.episode_id)
        self.log_scalar('Episode/Connectivity', metrics.avg_network_connectivity, metrics.episode_id)
        
        if metrics.policy_loss > 0:
            self.log_scalar('Training/Policy_Loss', metrics.policy_loss, metrics.episode_id)
        if metrics.value_loss > 0:
            self.log_scalar('Training/Value_Loss', metrics.value_loss, metrics.episode_id)
        if metrics.entropy > 0:
            self.log_scalar('Training/Entropy', metrics.entropy, metrics.episode_id)
    
    def increment_step(self):
        """Increment global step counter."""
        self.global_step += 1
    
    def close(self):
        """Close TensorBoard writer."""
        if self.enabled:
            self.writer.close()


def create_logger(log_dir: str = "./logs", use_tensorboard: bool = True):
    """
    Create and configure loggers.
    
    Args:
        log_dir: Directory for logs
        use_tensorboard: Whether to enable TensorBoard
        
    Returns:
        (performance_logger, tensorboard_logger)
    """
    perf_logger = PerformanceLogger(log_dir)
    tb_logger = TensorBoardLogger(log_dir) if use_tensorboard else None
    
    return perf_logger, tb_logger
