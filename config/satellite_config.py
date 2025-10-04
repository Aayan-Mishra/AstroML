"""
Satellite Configuration Module
Defines physical parameters, constraints, and operational limits for satellites.
"""

from dataclasses import dataclass
from typing import Tuple
import numpy as np


@dataclass
class SatelliteConfig:
    """Configuration for individual satellite parameters."""
    
    # Physical Parameters
    mass: float = 500.0  # kg
    max_thrust: float = 10.0  # Newtons
    fuel_capacity: float = 100.0  # kg
    initial_fuel: float = 100.0  # kg
    fuel_consumption_rate: float = 0.01  # kg per Newton-second
    
    # Orbital Parameters
    min_altitude: float = 400_000.0  # meters (400 km)
    max_altitude: float = 2_000_000.0  # meters (2000 km)
    nominal_altitude: float = 550_000.0  # meters (550 km - similar to Starlink)
    orbital_velocity: float = 7600.0  # m/s (approximate for LEO)
    
    # Safety Constraints
    min_safe_distance: float = 500.0  # meters between satellites
    emergency_fuel_reserve: float = 0.2  # 20% minimum fuel
    max_acceleration: float = 0.5  # m/s²
    collision_warning_distance: float = 1000.0  # meters
    
    # Communication Parameters
    communication_range: float = 5000_000.0  # meters (5000 km)
    max_data_rate: float = 100.0  # Mbps
    min_link_quality: float = 0.3  # minimum signal quality
    
    # Task Parameters
    imaging_cone_angle: float = np.radians(30)  # degrees
    imaging_ground_resolution: float = 1.0  # meters per pixel
    task_timeout: float = 300.0  # seconds
    
    # Sensor Parameters
    gps_accuracy: float = 1.0  # meters
    gyro_noise: float = 0.001  # radians
    accelerometer_noise: float = 0.01  # m/s²
    
    def __post_init__(self):
        """Validate configuration parameters."""
        assert self.mass > 0, "Mass must be positive"
        assert self.max_thrust > 0, "Max thrust must be positive"
        assert self.fuel_capacity > 0, "Fuel capacity must be positive"
        assert self.min_altitude < self.max_altitude, "Invalid altitude range"
        assert 0 < self.emergency_fuel_reserve < 1, "Emergency reserve must be 0-1"


@dataclass
class ConstellationConfig:
    """Configuration for satellite constellation."""
    
    num_satellites: int = 5
    orbital_planes: int = 2
    satellites_per_plane: int = 3
    plane_inclination: float = np.radians(53)  # degrees (similar to Starlink)
    
    # Initialization
    spawn_altitude: float = 550_000.0  # meters
    spawn_velocity_variance: float = 10.0  # m/s
    spawn_position_variance: float = 1000.0  # meters
    
    # Network Topology
    preferred_neighbors: int = 4  # target connections per satellite
    max_network_hops: int = 3  # maximum routing hops
    
    def __post_init__(self):
        """Validate constellation parameters."""
        assert self.num_satellites > 0, "Must have at least one satellite"
        assert self.orbital_planes > 0, "Must have at least one orbital plane"


@dataclass
class EnvironmentConfig:
    """Configuration for space environment simulation."""
    
    # Earth Parameters
    earth_radius: float = 6_371_000.0  # meters
    earth_mass: float = 5.972e24  # kg
    gravitational_constant: float = 6.674e-11  # N⋅m²/kg²
    earth_mu: float = 3.986e14  # m³/s² (standard gravitational parameter)
    
    # Atmospheric Drag (simplified)
    atmosphere_scale_height: float = 8500.0  # meters
    drag_coefficient: float = 2.2
    reference_area: float = 10.0  # m² (satellite cross-section)
    
    # Space Debris
    debris_density: float = 1e-15  # debris per cubic meter (simplified)
    debris_velocity_mean: float = 7500.0  # m/s
    debris_velocity_std: float = 500.0  # m/s
    
    # Solar Activity
    solar_pressure: float = 4.56e-6  # N/m² (at 1 AU)
    solar_activity_cycle: float = 11.0  # years
    
    # Simulation Parameters
    time_step: float = 1.0  # seconds (simulation time step)
    simulation_speed: float = 1.0  # real-time multiplier
    max_episode_steps: int = 10_000  # steps per episode
    
    # Coordinate System
    coordinate_system: str = "ECI"  # Earth-Centered Inertial
    reference_epoch: str = "J2000"  # Julian Date 2000.0
    
    def __post_init__(self):
        """Validate environment parameters."""
        assert self.time_step > 0, "Time step must be positive"
        assert self.max_episode_steps > 0, "Max steps must be positive"


@dataclass
class MissionConfig:
    """Configuration for mission objectives and tasks."""
    
    # Task Types
    task_types: Tuple[str, ...] = (
        "imaging",
        "signal_relay",
        "environmental_monitoring",
        "communication_node",
        "debris_tracking"
    )
    
    # Ground Targets
    num_ground_targets: int = 20
    target_latitude_range: Tuple[float, float] = (-60, 60)  # degrees
    target_priority_weights: Tuple[float, ...] = (1.0, 0.8, 0.6, 0.4, 0.2)
    
    # Coverage Requirements
    min_coverage_time: float = 60.0  # seconds
    revisit_time_target: float = 3600.0  # seconds (1 hour)
    coverage_angle_threshold: float = np.radians(45)  # degrees
    
    # Mission Duration
    mission_duration: float = 86400.0  # seconds (24 hours)
    planning_horizon: int = 100  # steps ahead for planning
    
    # Performance Metrics
    coverage_weight: float = 1.0
    fuel_efficiency_weight: float = 0.8
    task_completion_weight: float = 1.2
    network_connectivity_weight: float = 0.6
    
    def __post_init__(self):
        """Validate mission parameters."""
        assert self.num_ground_targets > 0, "Must have at least one target"
        assert len(self.task_types) > 0, "Must have at least one task type"


# Global configuration instances
SATELLITE_CONFIG = SatelliteConfig()
CONSTELLATION_CONFIG = ConstellationConfig()
ENVIRONMENT_CONFIG = EnvironmentConfig()
MISSION_CONFIG = MissionConfig()


def get_satellite_config() -> SatelliteConfig:
    """Get default satellite configuration."""
    return SATELLITE_CONFIG


def get_constellation_config() -> ConstellationConfig:
    """Get default constellation configuration."""
    return CONSTELLATION_CONFIG


def get_environment_config() -> EnvironmentConfig:
    """Get default environment configuration."""
    return ENVIRONMENT_CONFIG


def get_mission_config() -> MissionConfig:
    """Get default mission configuration."""
    return MISSION_CONFIG
