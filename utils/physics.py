"""
Physics Calculations Module
Implements orbital mechanics, trajectory prediction, and space environment physics.
"""

import numpy as np
from typing import Tuple, Optional
from dataclasses import dataclass


@dataclass
class OrbitalState:
    """Represents the complete state of a satellite in orbit."""
    position: np.ndarray  # [x, y, z] in meters (ECI)
    velocity: np.ndarray  # [vx, vy, vz] in m/s
    time: float  # mission elapsed time in seconds
    
    def __post_init__(self):
        """Validate orbital state."""
        self.position = np.array(self.position, dtype=np.float64)
        self.velocity = np.array(self.velocity, dtype=np.float64)


class OrbitalMechanics:
    """
    Handles orbital mechanics calculations using simplified two-body dynamics.
    For portfolio purposes, uses Newtonian approximations suitable for LEO satellites.
    """
    
    # Constants
    EARTH_RADIUS = 6_371_000.0  # meters
    EARTH_MU = 3.986004418e14  # m³/s² (standard gravitational parameter)
    J2 = 1.08263e-3  # Earth's oblateness coefficient
    
    def __init__(self, use_j2_perturbation: bool = True):
        """
        Initialize orbital mechanics calculator.
        
        Args:
            use_j2_perturbation: Include J2 oblateness effects
        """
        self.use_j2 = use_j2_perturbation
    
    def compute_gravitational_acceleration(
        self, 
        position: np.ndarray
    ) -> np.ndarray:
        """
        Compute gravitational acceleration at a given position.
        
        Args:
            position: Position vector [x, y, z] in meters
            
        Returns:
            Acceleration vector [ax, ay, az] in m/s²
        """
        r = np.linalg.norm(position)
        
        # Two-body gravitational acceleration
        accel = -self.EARTH_MU * position / (r ** 3)
        
        # Add J2 perturbation (Earth's oblateness)
        if self.use_j2:
            x, y, z = position
            r2 = r ** 2
            r5 = r ** 5
            
            factor = 1.5 * self.J2 * self.EARTH_MU * (self.EARTH_RADIUS ** 2)
            
            j2_accel = np.array([
                (factor / r5) * x * (5 * z**2 / r2 - 1),
                (factor / r5) * y * (5 * z**2 / r2 - 1),
                (factor / r5) * z * (5 * z**2 / r2 - 3)
            ])
            
            accel += j2_accel
        
        return accel
    
    def propagate_orbit(
        self,
        state: OrbitalState,
        thrust: np.ndarray,
        mass: float,
        dt: float,
        substeps: int = 10
    ) -> OrbitalState:
        """
        Propagate orbital state forward in time using RK4 integration.
        
        Args:
            state: Current orbital state
            thrust: Thrust vector [fx, fy, fz] in Newtons
            mass: Satellite mass in kg
            dt: Time step in seconds
            substeps: Number of integration substeps
            
        Returns:
            New orbital state after dt seconds
        """
        sub_dt = dt / substeps
        pos = state.position.copy()
        vel = state.velocity.copy()
        
        for _ in range(substeps):
            pos, vel = self._rk4_step(pos, vel, thrust, mass, sub_dt)
        
        return OrbitalState(
            position=pos,
            velocity=vel,
            time=state.time + dt
        )
    
    def _rk4_step(
        self,
        pos: np.ndarray,
        vel: np.ndarray,
        thrust: np.ndarray,
        mass: float,
        dt: float
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Single RK4 integration step.
        
        Args:
            pos: Position vector
            vel: Velocity vector
            thrust: Thrust vector in Newtons
            mass: Satellite mass in kg
            dt: Time step
            
        Returns:
            Updated (position, velocity)
        """
        def derivatives(p, v):
            accel_gravity = self.compute_gravitational_acceleration(p)
            accel_thrust = thrust / mass if mass > 0 else np.zeros(3)
            accel_total = accel_gravity + accel_thrust
            return v, accel_total
        
        # RK4 coefficients
        k1_vel, k1_acc = derivatives(pos, vel)
        k2_vel, k2_acc = derivatives(pos + 0.5*dt*k1_vel, vel + 0.5*dt*k1_acc)
        k3_vel, k3_acc = derivatives(pos + 0.5*dt*k2_vel, vel + 0.5*dt*k2_acc)
        k4_vel, k4_acc = derivatives(pos + dt*k3_vel, vel + dt*k3_acc)
        
        # Update
        new_pos = pos + (dt/6.0) * (k1_vel + 2*k2_vel + 2*k3_vel + k4_vel)
        new_vel = vel + (dt/6.0) * (k1_acc + 2*k2_acc + 2*k3_acc + k4_acc)
        
        return new_pos, new_vel
    
    def predict_trajectory(
        self,
        state: OrbitalState,
        thrust_sequence: np.ndarray,
        mass: float,
        dt: float,
        n_steps: int
    ) -> np.ndarray:
        """
        Predict future trajectory given a thrust sequence.
        
        Args:
            state: Initial state
            thrust_sequence: Array of thrust vectors [n_steps, 3]
            mass: Satellite mass
            dt: Time step
            n_steps: Number of steps to predict
            
        Returns:
            Predicted positions [n_steps, 3]
        """
        trajectory = np.zeros((n_steps, 3))
        current_state = state
        
        for i in range(n_steps):
            thrust = thrust_sequence[i] if i < len(thrust_sequence) else np.zeros(3)
            current_state = self.propagate_orbit(current_state, thrust, mass, dt)
            trajectory[i] = current_state.position
        
        return trajectory
    
    def compute_orbital_elements(self, state: OrbitalState) -> dict:
        """
        Compute classical orbital elements from state vectors.
        
        Args:
            state: Orbital state
            
        Returns:
            Dictionary with orbital elements:
                - semi_major_axis (a)
                - eccentricity (e)
                - inclination (i)
                - raan (Ω)
                - argument_of_perigee (ω)
                - true_anomaly (ν)
        """
        r = state.position
        v = state.velocity
        
        r_mag = np.linalg.norm(r)
        v_mag = np.linalg.norm(v)
        
        # Specific orbital energy
        energy = (v_mag ** 2) / 2 - self.EARTH_MU / r_mag
        
        # Semi-major axis
        a = -self.EARTH_MU / (2 * energy)
        
        # Angular momentum vector
        h = np.cross(r, v)
        h_mag = np.linalg.norm(h)
        
        # Eccentricity vector
        e_vec = np.cross(v, h) / self.EARTH_MU - r / r_mag
        e = np.linalg.norm(e_vec)
        
        # Inclination
        i = np.arccos(h[2] / h_mag)
        
        # Node vector
        n = np.array([-h[1], h[0], 0])
        n_mag = np.linalg.norm(n)
        
        # RAAN (Right Ascension of Ascending Node)
        if n_mag > 1e-10:
            raan = np.arccos(n[0] / n_mag)
            if n[1] < 0:
                raan = 2 * np.pi - raan
        else:
            raan = 0.0
        
        # Argument of perigee
        if n_mag > 1e-10 and e > 1e-10:
            omega = np.arccos(np.dot(n, e_vec) / (n_mag * e))
            if e_vec[2] < 0:
                omega = 2 * np.pi - omega
        else:
            omega = 0.0
        
        # True anomaly
        if e > 1e-10:
            nu = np.arccos(np.dot(e_vec, r) / (e * r_mag))
            if np.dot(r, v) < 0:
                nu = 2 * np.pi - nu
        else:
            nu = 0.0
        
        return {
            'semi_major_axis': a,
            'eccentricity': e,
            'inclination': i,
            'raan': raan,
            'argument_of_perigee': omega,
            'true_anomaly': nu,
            'period': 2 * np.pi * np.sqrt(a ** 3 / self.EARTH_MU)
        }


class CollisionDetection:
    """Collision detection and avoidance calculations."""
    
    def __init__(self, warning_distance: float = 1000.0, critical_distance: float = 500.0):
        """
        Initialize collision detector.
        
        Args:
            warning_distance: Distance to issue warning (meters)
            critical_distance: Minimum safe distance (meters)
        """
        self.warning_distance = warning_distance
        self.critical_distance = critical_distance
    
    def compute_closest_approach(
        self,
        state1: OrbitalState,
        state2: OrbitalState,
        dt: float,
        max_time: float = 600.0
    ) -> Tuple[float, float]:
        """
        Compute time and distance of closest approach between two satellites.
        
        Args:
            state1: First satellite state
            state2: Second satellite state
            dt: Time step for prediction
            max_time: Maximum time to predict ahead
            
        Returns:
            (time_of_closest_approach, minimum_distance)
        """
        # Relative position and velocity
        rel_pos = state1.position - state2.position
        rel_vel = state1.velocity - state2.velocity
        
        # Time of closest approach (simplified linear approximation)
        if np.linalg.norm(rel_vel) > 1e-6:
            t_ca = -np.dot(rel_pos, rel_vel) / np.dot(rel_vel, rel_vel)
            t_ca = np.clip(t_ca, 0, max_time)
        else:
            t_ca = 0.0
        
        # Distance at closest approach
        pos_at_ca = rel_pos + rel_vel * t_ca
        min_distance = np.linalg.norm(pos_at_ca)
        
        return t_ca, min_distance
    
    def check_collision_risk(
        self,
        state1: OrbitalState,
        state2: OrbitalState,
        dt: float = 1.0
    ) -> dict:
        """
        Check collision risk between two satellites.
        
        Args:
            state1: First satellite state
            state2: Second satellite state
            dt: Time step
            
        Returns:
            Dictionary with risk assessment
        """
        current_distance = np.linalg.norm(state1.position - state2.position)
        t_ca, min_distance = self.compute_closest_approach(state1, state2, dt)
        
        return {
            'current_distance': current_distance,
            'minimum_distance': min_distance,
            'time_to_closest_approach': t_ca,
            'collision_warning': min_distance < self.warning_distance,
            'collision_critical': min_distance < self.critical_distance,
            'collision_imminent': min_distance < self.critical_distance and t_ca < 60.0
        }


class AtmosphericDrag:
    """Simplified atmospheric drag model for LEO satellites."""
    
    def __init__(self, cd: float = 2.2, area: float = 10.0):
        """
        Initialize drag model.
        
        Args:
            cd: Drag coefficient
            area: Cross-sectional area (m²)
        """
        self.cd = cd
        self.area = area
        self.scale_height = 8500.0  # meters
        self.rho0 = 1.225  # kg/m³ at sea level
    
    def compute_density(self, altitude: float) -> float:
        """
        Compute atmospheric density at given altitude.
        
        Args:
            altitude: Altitude above Earth surface (meters)
            
        Returns:
            Atmospheric density (kg/m³)
        """
        h = altitude - OrbitalMechanics.EARTH_RADIUS
        return self.rho0 * np.exp(-h / self.scale_height)
    
    def compute_drag_acceleration(
        self,
        position: np.ndarray,
        velocity: np.ndarray,
        mass: float
    ) -> np.ndarray:
        """
        Compute drag acceleration.
        
        Args:
            position: Satellite position
            velocity: Satellite velocity
            mass: Satellite mass
            
        Returns:
            Drag acceleration vector
        """
        altitude = np.linalg.norm(position)
        rho = self.compute_density(altitude)
        
        v_mag = np.linalg.norm(velocity)
        if v_mag < 1e-6:
            return np.zeros(3)
        
        drag_force = -0.5 * rho * self.cd * self.area * v_mag * velocity
        drag_accel = drag_force / mass
        
        return drag_accel


class CoverageCalculator:
    """Calculate ground coverage and visibility for satellites."""
    
    def __init__(self, earth_radius: float = 6_371_000.0):
        """
        Initialize coverage calculator.
        
        Args:
            earth_radius: Earth radius in meters
        """
        self.earth_radius = earth_radius
    
    def compute_ground_track(
        self,
        satellite_position: np.ndarray
    ) -> Tuple[float, float]:
        """
        Compute ground track (latitude, longitude) under satellite.
        
        Args:
            satellite_position: Satellite position [x, y, z]
            
        Returns:
            (latitude, longitude) in radians
        """
        x, y, z = satellite_position
        r = np.linalg.norm(satellite_position)
        
        lat = np.arcsin(z / r)
        lon = np.arctan2(y, x)
        
        return lat, lon
    
    def compute_coverage_area(
        self,
        satellite_position: np.ndarray,
        elevation_angle: float = np.radians(10)
    ) -> float:
        """
        Compute ground coverage area for a satellite.
        
        Args:
            satellite_position: Satellite position
            elevation_angle: Minimum elevation angle for coverage
            
        Returns:
            Coverage area in square meters
        """
        altitude = np.linalg.norm(satellite_position) - self.earth_radius
        
        # Maximum viewing angle from satellite
        # Clamp value to [-1, 1] to prevent arccos domain errors
        cos_value = self.earth_radius / (self.earth_radius + altitude) * np.cos(elevation_angle)
        cos_value = np.clip(cos_value, -1.0, 1.0)
        eta = np.arccos(cos_value) - elevation_angle
        
        # Coverage radius on Earth's surface
        coverage_radius = self.earth_radius * eta
        
        # Coverage area (circular approximation)
        coverage_area = np.pi * coverage_radius ** 2
        
        return coverage_area
    
    def is_target_visible(
        self,
        satellite_position: np.ndarray,
        target_position: np.ndarray,
        min_elevation: float = np.radians(10)
    ) -> bool:
        """
        Check if ground target is visible from satellite.
        
        Args:
            satellite_position: Satellite position
            target_position: Ground target position
            min_elevation: Minimum elevation angle
            
        Returns:
            True if target is visible
        """
        # Vector from target to satellite
        los_vector = satellite_position - target_position
        
        # Angle between LOS and local vertical at target
        elevation = np.pi/2 - np.arccos(
            np.dot(los_vector, target_position) / 
            (np.linalg.norm(los_vector) * np.linalg.norm(target_position))
        )
        
        return elevation >= min_elevation
