"""
Environment Configuration Module
Defines simulation environment settings and parameters.
"""

from dataclasses import dataclass
from typing import Dict, Any
import numpy as np


@dataclass
class SimulationConfig:
    """Configuration for simulation environment."""
    
    # Time Settings
    time_step: float = 1.0  # seconds
    max_episode_steps: int = 10_000  # maximum steps per episode
    real_time_factor: float = 1.0  # simulation speed multiplier
    
    # Rendering
    render_mode: str = "none"  # none, human, rgb_array
    render_fps: int = 30
    
    # Random Seed
    seed: int = 42
    deterministic: bool = False
    
    # Physics Simulation
    physics_substeps: int = 10  # substeps per time_step for accuracy
    use_simplified_physics: bool = True  # simplified vs full orbital mechanics
    
    def __post_init__(self):
        """Validate simulation parameters."""
        assert self.time_step > 0, "Time step must be positive"
        assert self.max_episode_steps > 0, "Max steps must be positive"


@dataclass
class VisualizationConfig:
    """Configuration for 3D visualization (optional demo layer)."""
    
    # Window Settings
    window_width: int = 1920
    window_height: int = 1080
    fullscreen: bool = False
    
    # Camera Settings
    camera_position: tuple = (0, 0, 2_000_000)  # meters from origin
    camera_target: tuple = (0, 0, 0)
    camera_fov: float = 60.0  # degrees
    camera_near: float = 1000.0  # meters
    camera_far: float = 10_000_000.0  # meters
    
    # Visualization Elements
    show_earth: bool = True
    show_orbits: bool = True
    show_trajectories: bool = True
    show_communication_links: bool = True
    show_ground_targets: bool = True
    show_collision_zones: bool = True
    
    # Trajectory Prediction
    prediction_steps: int = 100  # future steps to predict
    trajectory_line_width: float = 2.0
    
    # Color Scheme
    satellite_color: tuple = (0.2, 0.6, 1.0)  # RGB
    active_satellite_color: tuple = (1.0, 0.8, 0.2)
    trajectory_color: tuple = (0.5, 0.5, 0.5)
    collision_zone_color: tuple = (1.0, 0.2, 0.2)
    communication_link_color: tuple = (0.2, 1.0, 0.2)
    
    # Labels and Text
    show_labels: bool = True
    show_metrics: bool = True
    font_size: int = 12
    
    # Performance
    max_particles: int = 1000  # for effects
    use_shadows: bool = False
    use_anti_aliasing: bool = True
    
    # Recording
    enable_recording: bool = False
    recording_fps: int = 30
    recording_path: str = "./recordings"
    
    def __post_init__(self):
        """Validate visualization parameters."""
        assert self.window_width > 0 and self.window_height > 0, "Invalid window size"
        assert 0 < self.camera_fov < 180, "FOV must be between 0 and 180 degrees"


@dataclass
class ObservationConfig:
    """Configuration for agent observation space."""
    
    # Observation Components
    include_position: bool = True
    include_velocity: bool = True
    include_acceleration: bool = False
    include_fuel: bool = True
    include_task_status: bool = True
    include_neighbor_info: bool = True
    include_ground_target_info: bool = True
    include_time: bool = True
    
    # Neighbor Observations
    max_neighbors: int = 5  # maximum neighbors to observe
    neighbor_observation_radius: float = 5_000_000.0  # meters
    
    # Ground Target Observations
    max_ground_targets: int = 10
    ground_target_observation_angle: float = np.radians(60)  # degrees
    
    # Normalization
    normalize_observations: bool = True
    observation_clip: float = 10.0  # clip normalized obs to [-clip, +clip]
    
    # Noise (sensor uncertainty)
    position_noise_std: float = 1.0  # meters
    velocity_noise_std: float = 0.1  # m/s
    add_sensor_noise: bool = True
    
    def __post_init__(self):
        """Validate observation parameters."""
        assert self.max_neighbors > 0, "Must observe at least one neighbor"


@dataclass
class ActionConfig:
    """Configuration for agent action space."""
    
    # Action Type
    action_type: str = "continuous"  # continuous or discrete
    
    # Continuous Actions
    thrust_magnitude_range: tuple = (0.0, 1.0)  # normalized
    thrust_direction_range: tuple = (-1.0, 1.0)  # normalized xyz
    
    # Discrete Actions
    num_thrust_directions: int = 26  # 6 cardinal + 8 diagonal + 12 inter-cardinal + no-op
    num_thrust_magnitudes: int = 5  # 0%, 25%, 50%, 75%, 100%
    
    # Task Selection
    num_task_types: int = 5
    task_selection_discrete: bool = True
    
    # Action Smoothing
    action_smoothing: bool = True
    smoothing_factor: float = 0.3  # blend factor with previous action
    
    # Action Constraints
    max_thrust_change_per_step: float = 0.1  # maximum change in thrust per step
    
    def __post_init__(self):
        """Validate action parameters."""
        assert self.action_type in ["continuous", "discrete"], "Invalid action type"


# Global configuration instances
SIMULATION_CONFIG = SimulationConfig()
VISUALIZATION_CONFIG = VisualizationConfig()
OBSERVATION_CONFIG = ObservationConfig()
ACTION_CONFIG = ActionConfig()


def get_simulation_config() -> SimulationConfig:
    """Get default simulation configuration."""
    return SIMULATION_CONFIG


def get_visualization_config() -> VisualizationConfig:
    """Get default visualization configuration."""
    return VISUALIZATION_CONFIG


def get_observation_config() -> ObservationConfig:
    """Get default observation configuration."""
    return OBSERVATION_CONFIG


def get_action_config() -> ActionConfig:
    """Get default action configuration."""
    return ACTION_CONFIG


def get_all_configs() -> Dict[str, Any]:
    """Get all configuration objects as a dictionary."""
    return {
        "simulation": SIMULATION_CONFIG,
        "visualization": VISUALIZATION_CONFIG,
        "observation": OBSERVATION_CONFIG,
        "action": ACTION_CONFIG,
    }
