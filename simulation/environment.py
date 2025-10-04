"""
Satellite Environment Simulation
Gymnasium-style environment for satellite constellation.
"""

import numpy as np
import gymnasium as gym
from gymnasium import spaces
from typing import Dict, List, Tuple, Any, Optional

from agents.satellite_agent import SatelliteState
from utils.physics import OrbitalMechanics, OrbitalState, CoverageCalculator
from utils.rewards import RewardFunction
from utils.safety import SafetyConstraints
from config.satellite_config import SatelliteConfig, ConstellationConfig


class SatelliteEnvironment(gym.Env):
    """
    Gym environment for multi-satellite constellation control.
    """
    
    def __init__(
        self,
        num_satellites: int = 5,
        satellite_config: Optional[SatelliteConfig] = None,
        constellation_config: Optional[ConstellationConfig] = None,
        max_steps: int = 10_000,
        dt: float = 1.0
    ):
        """
        Initialize satellite environment.
        
        Args:
            num_satellites: Number of satellites in constellation
            satellite_config: Satellite configuration
            constellation_config: Constellation configuration
            max_steps: Maximum steps per episode
            dt: Simulation time step
        """
        super().__init__()
        
        self.num_satellites = num_satellites
        self.satellite_config = satellite_config or SatelliteConfig()
        self.constellation_config = constellation_config or ConstellationConfig()
        self.max_steps = max_steps
        self.dt = dt
        
        # Physics and utilities
        self.orbital_mechanics = OrbitalMechanics(use_j2_perturbation=True)
        self.coverage_calculator = CoverageCalculator()
        self.reward_function = RewardFunction()
        self.safety_constraints = SafetyConstraints()
        
        # State variables
        self.satellite_states: Dict[int, SatelliteState] = {}
        self.current_step = 0
        
        # Ground targets
        self.ground_targets = self._generate_ground_targets(20)
        
        # Observation and action spaces (per satellite)
        # Observation: [pos(3), vel(3), fuel(1), task_progress(1), neighbors(2*4=8)]
        # Total: 3 + 3 + 1 + 1 + 8 = 16
        self.observation_space = spaces.Box(
            low=-np.inf, high=np.inf,
            shape=(16,), dtype=np.float32
        )
        
        # Action: [thrust_x, thrust_y, thrust_z, task_selection]
        self.action_space = spaces.Box(
            low=-1.0, high=1.0,
            shape=(4,), dtype=np.float32
        )
    
    def reset(self) -> Dict[int, np.ndarray]:
        """
        Reset environment to initial state.
        
        Returns:
            Initial observations for all satellites
        """
        self.current_step = 0
        self.satellite_states = {}
        
        # Initialize satellites in constellation
        for sat_id in range(self.num_satellites):
            self.satellite_states[sat_id] = self._initialize_satellite(sat_id)
        
        return self._get_observations()
    
    def step(
        self,
        actions: Dict[int, np.ndarray]
    ) -> Tuple[Dict[int, np.ndarray], Dict[int, float], Dict[int, bool], Dict[str, Any]]:
        """
        Execute one environment step.
        
        Args:
            actions: Dictionary of actions per satellite
            
        Returns:
            (observations, rewards, dones, info)
        """
        self.current_step += 1
        
        # Apply actions and propagate orbits
        next_states = {}
        for sat_id, action in actions.items():
            state = self.satellite_states[sat_id]
            next_state = self._apply_action(state, action)
            next_states[sat_id] = next_state
        
        self.satellite_states = next_states
        
        # Compute rewards
        rewards = self._compute_rewards(actions)
        
        # Check if episode is done
        done = self.current_step >= self.max_steps
        dones = {sat_id: done for sat_id in self.satellite_states.keys()}
        dones['__all__'] = done
        
        # Additional info
        info = self._get_info()
        
        # Get next observations
        observations = self._get_observations()
        
        return observations, rewards, dones, info
    
    def _initialize_satellite(self, sat_id: int) -> SatelliteState:
        """Initialize a satellite in orbit."""
        # Distribute satellites in orbital planes
        plane_idx = sat_id % self.constellation_config.orbital_planes
        sat_in_plane = sat_id // self.constellation_config.orbital_planes
        
        # Orbital parameters
        altitude = self.satellite_config.nominal_altitude
        inclination = self.constellation_config.plane_inclination
        raan = plane_idx * (2 * np.pi / self.constellation_config.orbital_planes)
        true_anomaly = sat_in_plane * (2 * np.pi / self.constellation_config.satellites_per_plane)
        
        # Convert to Cartesian coordinates (simplified)
        r = altitude + OrbitalMechanics.EARTH_RADIUS
        
        x = r * np.cos(true_anomaly) * np.cos(raan)
        y = r * np.cos(true_anomaly) * np.sin(raan)
        z = r * np.sin(true_anomaly) * np.sin(inclination)
        
        position = np.array([x, y, z])
        
        # Orbital velocity (circular orbit approximation)
        v = np.sqrt(OrbitalMechanics.EARTH_MU / r)
        
        # Velocity perpendicular to position
        velocity = np.array([
            -v * np.sin(true_anomaly) * np.cos(raan),
            -v * np.sin(true_anomaly) * np.sin(raan),
            v * np.cos(true_anomaly) * np.sin(inclination)
        ])
        
        return SatelliteState(
            satellite_id=sat_id,
            position=position,
            velocity=velocity,
            fuel=self.satellite_config.initial_fuel,
            mass=self.satellite_config.mass
        )
    
    def _apply_action(self, state: SatelliteState, action: np.ndarray) -> SatelliteState:
        """
        Apply action to satellite and propagate orbit.
        
        Args:
            state: Current satellite state
            action: Action vector [thrust_x, thrust_y, thrust_z, task_selection]
            
        Returns:
            Next satellite state
        """
        # Extract thrust command
        thrust_command = action[:3]
        
        # Scale to actual thrust (Newtons)
        thrust = thrust_command * self.satellite_config.max_thrust
        
        # Compute fuel consumption
        thrust_magnitude = np.linalg.norm(thrust)
        fuel_consumed = (
            thrust_magnitude * self.satellite_config.fuel_consumption_rate * self.dt
        )
        
        new_fuel = max(0.0, state.fuel - fuel_consumed)
        
        # If out of fuel, no thrust
        if new_fuel == 0.0:
            thrust = np.zeros(3)
        
        # Propagate orbit
        orbital_state = OrbitalState(
            position=state.position,
            velocity=state.velocity,
            time=float(self.current_step)
        )
        
        next_orbital_state = self.orbital_mechanics.propagate_orbit(
            orbital_state,
            thrust,
            state.mass,
            self.dt
        )
        
        # Update task progress (simplified)
        task_progress = min(1.0, state.task_progress + 0.01)
        
        return SatelliteState(
            satellite_id=state.satellite_id,
            position=next_orbital_state.position,
            velocity=next_orbital_state.velocity,
            fuel=new_fuel,
            mass=state.mass,
            task_progress=task_progress,
            active_task=state.active_task
        )
    
    def _get_observations(self) -> Dict[int, np.ndarray]:
        """Get observations for all satellites."""
        observations = {}
        
        for sat_id, state in self.satellite_states.items():
            # Get neighbor info
            neighbor_info = self._get_neighbor_info(sat_id, max_neighbors=2)
            
            # Construct observation
            obs = np.concatenate([
                state.position / 1e6,  # Normalized position
                state.velocity / 1e3,  # Normalized velocity
                [state.fuel / 100.0],  # Normalized fuel
                [state.task_progress],  # Task progress
                neighbor_info  # Neighbor states
            ])
            
            observations[sat_id] = obs.astype(np.float32)
        
        return observations
    
    def _get_neighbor_info(self, sat_id: int, max_neighbors: int = 2) -> np.ndarray:
        """Get information about neighboring satellites."""
        state = self.satellite_states[sat_id]
        
        # Find closest neighbors
        distances = []
        for other_id, other_state in self.satellite_states.items():
            if other_id != sat_id:
                dist = np.linalg.norm(state.position - other_state.position)
                distances.append((dist, other_id))
        
        distances.sort()
        
        # Get info for closest neighbors
        neighbor_info = []
        for i in range(min(max_neighbors, len(distances))):
            _, other_id = distances[i]
            other_state = self.satellite_states[other_id]
            
            # Relative position and distance
            rel_pos = (other_state.position - state.position) / 1e6
            neighbor_info.extend(rel_pos)
            neighbor_info.append(distances[i][0] / 1e6)
        
        # Pad if fewer neighbors
        while len(neighbor_info) < max_neighbors * 4:
            neighbor_info.append(0.0)
        
        return np.array(neighbor_info[:max_neighbors * 4])
    
    def _compute_rewards(self, actions: Dict[int, np.ndarray]) -> Dict[int, float]:
        """Compute rewards for all satellites."""
        rewards = {}
        
        for sat_id, action in actions.items():
            state = self.satellite_states[sat_id]
            
            # Compute coverage
            coverage_area = self.coverage_calculator.compute_coverage_area(
                state.position
            )
            
            # Get neighbor distances
            neighbor_distances = [
                np.linalg.norm(state.position - s.position)
                for sid, s in self.satellite_states.items()
                if sid != sat_id
            ]
            
            # Build info dict
            info = {
                'coverage_area': coverage_area,
                'neighbor_distances': neighbor_distances,
                'min_safe_distance': self.satellite_config.min_safe_distance,
                'warning_distance': self.satellite_config.collision_warning_distance,
                'network_connected': True,
                'num_comm_links': len(self.satellite_states) - 1
            }
            
            # Compute reward
            reward_components = self.reward_function.compute_reward(
                state.to_dict(),
                action,
                state.to_dict(),  # Simplified: using same state
                info
            )
            
            rewards[sat_id] = reward_components.total
        
        return rewards
    
    def _generate_ground_targets(self, num_targets: int) -> List[np.ndarray]:
        """Generate random ground targets."""
        targets = []
        
        for _ in range(num_targets):
            # Random latitude and longitude
            lat = np.random.uniform(-np.pi/3, np.pi/3)  # ±60 degrees
            lon = np.random.uniform(-np.pi, np.pi)
            
            # Convert to Cartesian
            r = OrbitalMechanics.EARTH_RADIUS
            x = r * np.cos(lat) * np.cos(lon)
            y = r * np.cos(lat) * np.sin(lon)
            z = r * np.sin(lat)
            
            targets.append(np.array([x, y, z]))
        
        return targets
    
    def _get_info(self) -> Dict[str, Any]:
        """Get additional environment info."""
        # Compute actual coverage
        covered_targets = set()
        total_coverage_area = 0.0
        
        for sat_id, state in self.satellite_states.items():
            # Check which targets are visible
            for target_idx, target_pos in enumerate(self.ground_targets):
                if self.coverage_calculator.is_target_visible(
                    state.position, target_pos, min_elevation=np.radians(10)
                ):
                    covered_targets.add(target_idx)
            
            # Add coverage area
            area = self.coverage_calculator.compute_coverage_area(state.position)
            total_coverage_area += area
        
        # Coverage percentage (fraction of targets covered)
        coverage_percent = len(covered_targets) / len(self.ground_targets) if self.ground_targets else 0.0
        
        # Check for collisions
        collision_count = 0
        for i, (id1, state1) in enumerate(self.satellite_states.items()):
            for id2, state2 in list(self.satellite_states.items())[i+1:]:
                dist = np.linalg.norm(state1.position - state2.position)
                if dist < self.satellite_config.min_safe_distance:
                    collision_count += 1
        
        return {
            'current_step': self.current_step,
            'num_satellites': len(self.satellite_states),
            'ground_targets': self.ground_targets,
            'coverage': coverage_percent,
            'covered_targets': len(covered_targets),
            'total_targets': len(self.ground_targets),
            'coverage_area': total_coverage_area,
            'collisions': collision_count
        }
    
    def render(self, mode: str = 'human'):
        """Render environment (optional)."""
        if mode == 'human':
            print(f"\n=== Step {self.current_step} ===")
            for sat_id, state in self.satellite_states.items():
                altitude = np.linalg.norm(state.position) - OrbitalMechanics.EARTH_RADIUS
                print(f"Satellite {sat_id}:")
                print(f"  Altitude: {altitude/1000:.1f} km")
                print(f"  Fuel: {state.fuel:.1f} kg")
                print(f"  Task Progress: {state.task_progress*100:.1f}%")
