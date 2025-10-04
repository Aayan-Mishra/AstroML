"""
Safety and Governance Module
Implements hard constraints, fail-safe mechanisms, and safety overrides.
"""

import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


class SafetyLevel(Enum):
    """Safety violation severity levels."""
    SAFE = 0
    WARNING = 1
    CRITICAL = 2
    EMERGENCY = 3


@dataclass
class SafetyViolation:
    """Represents a safety constraint violation."""
    level: SafetyLevel
    constraint: str
    description: str
    current_value: float
    threshold: float
    timestamp: float


class SafetyConstraints:
    """
    Enforces hard safety constraints for satellite operations.
    Provides fail-safe mechanisms and override capabilities.
    """
    
    def __init__(
        self,
        min_safe_distance: float = 500.0,  # meters
        min_fuel_reserve: float = 0.2,  # 20%
        max_acceleration: float = 0.5,  # m/s²
        min_altitude: float = 400_000.0,  # meters
        max_altitude: float = 2_000_000.0,  # meters
        max_fuel_consumption_rate: float = 0.1  # kg/s
    ):
        """
        Initialize safety constraints.
        
        Args:
            min_safe_distance: Minimum distance between satellites
            min_fuel_reserve: Minimum fuel reserve (fraction)
            max_acceleration: Maximum allowed acceleration
            min_altitude: Minimum orbital altitude
            max_altitude: Maximum orbital altitude
            max_fuel_consumption_rate: Maximum fuel consumption rate
        """
        self.min_safe_distance = min_safe_distance
        self.min_fuel_reserve = min_fuel_reserve
        self.max_acceleration = max_acceleration
        self.min_altitude = min_altitude
        self.max_altitude = max_altitude
        self.max_fuel_consumption_rate = max_fuel_consumption_rate
        
        # Violation history
        self.violations: List[SafetyViolation] = []
        
        # Statistics
        self.total_checks = 0
        self.total_violations = 0
        self.overrides_activated = 0
    
    def check_all_constraints(
        self,
        state: Dict[str, Any],
        action: np.ndarray,
        neighbor_states: List[Dict[str, Any]],
        timestamp: float
    ) -> Tuple[bool, List[SafetyViolation]]:
        """
        Check all safety constraints.
        
        Args:
            state: Current satellite state
            action: Proposed action
            neighbor_states: States of neighboring satellites
            timestamp: Current simulation time
            
        Returns:
            (is_safe, list of violations)
        """
        self.total_checks += 1
        violations = []
        
        # 1. Collision avoidance
        collision_violations = self._check_collision_constraints(
            state, neighbor_states, timestamp
        )
        violations.extend(collision_violations)
        
        # 2. Fuel constraints
        fuel_violations = self._check_fuel_constraints(state, action, timestamp)
        violations.extend(fuel_violations)
        
        # 3. Acceleration limits
        accel_violations = self._check_acceleration_constraints(action, state, timestamp)
        violations.extend(accel_violations)
        
        # 4. Altitude limits
        altitude_violations = self._check_altitude_constraints(state, timestamp)
        violations.extend(altitude_violations)
        
        # Update statistics
        if violations:
            self.total_violations += len(violations)
            self.violations.extend(violations)
        
        # System is safe only if no CRITICAL or EMERGENCY violations
        is_safe = not any(
            v.level in [SafetyLevel.CRITICAL, SafetyLevel.EMERGENCY] 
            for v in violations
        )
        
        return is_safe, violations
    
    def _check_collision_constraints(
        self,
        state: Dict[str, Any],
        neighbor_states: List[Dict[str, Any]],
        timestamp: float
    ) -> List[SafetyViolation]:
        """Check collision avoidance constraints."""
        violations = []
        position = np.array(state.get('position', [0, 0, 0]))
        
        for neighbor in neighbor_states:
            neighbor_pos = np.array(neighbor.get('position', [0, 0, 0]))
            distance = np.linalg.norm(position - neighbor_pos)
            
            if distance < self.min_safe_distance * 0.5:
                # EMERGENCY: Imminent collision
                violations.append(SafetyViolation(
                    level=SafetyLevel.EMERGENCY,
                    constraint="collision_avoidance",
                    description=f"Imminent collision: {distance:.1f}m < {self.min_safe_distance*0.5:.1f}m",
                    current_value=distance,
                    threshold=self.min_safe_distance * 0.5,
                    timestamp=timestamp
                ))
            elif distance < self.min_safe_distance:
                # CRITICAL: Below minimum safe distance
                violations.append(SafetyViolation(
                    level=SafetyLevel.CRITICAL,
                    constraint="collision_avoidance",
                    description=f"Below minimum safe distance: {distance:.1f}m < {self.min_safe_distance:.1f}m",
                    current_value=distance,
                    threshold=self.min_safe_distance,
                    timestamp=timestamp
                ))
            elif distance < self.min_safe_distance * 2:
                # WARNING: Approaching minimum safe distance
                violations.append(SafetyViolation(
                    level=SafetyLevel.WARNING,
                    constraint="collision_avoidance",
                    description=f"Approaching minimum safe distance: {distance:.1f}m",
                    current_value=distance,
                    threshold=self.min_safe_distance * 2,
                    timestamp=timestamp
                ))
        
        return violations
    
    def _check_fuel_constraints(
        self,
        state: Dict[str, Any],
        action: np.ndarray,
        timestamp: float
    ) -> List[SafetyViolation]:
        """Check fuel level and consumption constraints."""
        violations = []
        
        fuel = state.get('fuel', 100.0)
        fuel_capacity = state.get('fuel_capacity', 100.0)
        fuel_percentage = fuel / fuel_capacity
        
        # Fuel reserve check
        if fuel_percentage < self.min_fuel_reserve * 0.5:
            # EMERGENCY: Critical fuel level
            violations.append(SafetyViolation(
                level=SafetyLevel.EMERGENCY,
                constraint="fuel_reserve",
                description=f"Critical fuel level: {fuel_percentage*100:.1f}%",
                current_value=fuel_percentage,
                threshold=self.min_fuel_reserve * 0.5,
                timestamp=timestamp
            ))
        elif fuel_percentage < self.min_fuel_reserve:
            # CRITICAL: Below minimum reserve
            violations.append(SafetyViolation(
                level=SafetyLevel.CRITICAL,
                constraint="fuel_reserve",
                description=f"Below minimum fuel reserve: {fuel_percentage*100:.1f}%",
                current_value=fuel_percentage,
                threshold=self.min_fuel_reserve,
                timestamp=timestamp
            ))
        elif fuel_percentage < self.min_fuel_reserve * 1.5:
            # WARNING: Approaching minimum reserve
            violations.append(SafetyViolation(
                level=SafetyLevel.WARNING,
                constraint="fuel_reserve",
                description=f"Low fuel warning: {fuel_percentage*100:.1f}%",
                current_value=fuel_percentage,
                threshold=self.min_fuel_reserve * 1.5,
                timestamp=timestamp
            ))
        
        # Fuel consumption rate check
        thrust = np.linalg.norm(action[:3]) if len(action) >= 3 else 0.0
        consumption_rate = state.get('fuel_consumption_rate', 0.01) * thrust
        
        if consumption_rate > self.max_fuel_consumption_rate:
            violations.append(SafetyViolation(
                level=SafetyLevel.WARNING,
                constraint="fuel_consumption_rate",
                description=f"High fuel consumption: {consumption_rate:.3f} kg/s",
                current_value=consumption_rate,
                threshold=self.max_fuel_consumption_rate,
                timestamp=timestamp
            ))
        
        return violations
    
    def _check_acceleration_constraints(
        self,
        action: np.ndarray,
        state: Dict[str, Any],
        timestamp: float
    ) -> List[SafetyViolation]:
        """Check acceleration limits."""
        violations = []
        
        thrust = action[:3] if len(action) >= 3 else np.zeros(3)
        mass = state.get('mass', 500.0)
        
        acceleration = np.linalg.norm(thrust) / mass if mass > 0 else 0.0
        
        if acceleration > self.max_acceleration * 1.5:
            # CRITICAL: Excessive acceleration
            violations.append(SafetyViolation(
                level=SafetyLevel.CRITICAL,
                constraint="max_acceleration",
                description=f"Excessive acceleration: {acceleration:.2f} m/s²",
                current_value=acceleration,
                threshold=self.max_acceleration * 1.5,
                timestamp=timestamp
            ))
        elif acceleration > self.max_acceleration:
            # WARNING: Above recommended limit
            violations.append(SafetyViolation(
                level=SafetyLevel.WARNING,
                constraint="max_acceleration",
                description=f"High acceleration: {acceleration:.2f} m/s²",
                current_value=acceleration,
                threshold=self.max_acceleration,
                timestamp=timestamp
            ))
        
        return violations
    
    def _check_altitude_constraints(
        self,
        state: Dict[str, Any],
        timestamp: float
    ) -> List[SafetyViolation]:
        """Check orbital altitude limits."""
        violations = []
        
        position = np.array(state.get('position', [0, 0, 0]))
        altitude = np.linalg.norm(position)
        
        if altitude < self.min_altitude:
            # CRITICAL: Below minimum altitude
            violations.append(SafetyViolation(
                level=SafetyLevel.CRITICAL,
                constraint="min_altitude",
                description=f"Below minimum altitude: {altitude/1000:.1f} km",
                current_value=altitude,
                threshold=self.min_altitude,
                timestamp=timestamp
            ))
        elif altitude > self.max_altitude:
            # CRITICAL: Above maximum altitude
            violations.append(SafetyViolation(
                level=SafetyLevel.CRITICAL,
                constraint="max_altitude",
                description=f"Above maximum altitude: {altitude/1000:.1f} km",
                current_value=altitude,
                threshold=self.max_altitude,
                timestamp=timestamp
            ))
        elif altitude < self.min_altitude * 1.05:
            # WARNING: Approaching minimum altitude
            violations.append(SafetyViolation(
                level=SafetyLevel.WARNING,
                constraint="min_altitude",
                description=f"Approaching minimum altitude: {altitude/1000:.1f} km",
                current_value=altitude,
                threshold=self.min_altitude * 1.05,
                timestamp=timestamp
            ))
        
        return violations
    
    def get_safe_action(
        self,
        state: Dict[str, Any],
        proposed_action: np.ndarray,
        neighbor_states: List[Dict[str, Any]]
    ) -> np.ndarray:
        """
        Override unsafe action with safe alternative.
        
        Args:
            state: Current state
            proposed_action: Proposed (potentially unsafe) action
            neighbor_states: Neighboring satellites
            
        Returns:
            Safe action
        """
        self.overrides_activated += 1
        safe_action = proposed_action.copy()
        
        # Check collision avoidance needs
        position = np.array(state.get('position', [0, 0, 0]))
        velocity = np.array(state.get('velocity', [0, 0, 0]))
        
        for neighbor in neighbor_states:
            neighbor_pos = np.array(neighbor.get('position', [0, 0, 0]))
            distance = np.linalg.norm(position - neighbor_pos)
            
            if distance < self.min_safe_distance * 1.5:
                # Compute avoidance vector (add epsilon to prevent division by zero)
                avoidance_direction = (position - neighbor_pos) / (distance + 1e-6)
                
                # Override thrust to move away
                safe_action[:3] = avoidance_direction * 0.3  # Conservative thrust
        
        # Check fuel constraints
        fuel_percentage = state.get('fuel', 100.0) / state.get('fuel_capacity', 100.0)
        if fuel_percentage < self.min_fuel_reserve * 1.2:
            # Reduce thrust to conserve fuel
            safe_action[:3] *= 0.5
        
        # Check acceleration limits
        mass = state.get('mass', 500.0)
        thrust = np.linalg.norm(safe_action[:3])
        acceleration = thrust / mass if mass > 0 else 0.0
        
        if acceleration > self.max_acceleration:
            # Scale down to maximum allowed
            scale_factor = self.max_acceleration / acceleration
            safe_action[:3] *= scale_factor
        
        return safe_action
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get safety monitoring statistics."""
        return {
            'total_checks': self.total_checks,
            'total_violations': self.total_violations,
            'overrides_activated': self.overrides_activated,
            'violation_rate': self.total_violations / self.total_checks if self.total_checks > 0 else 0,
            'recent_violations': len([v for v in self.violations[-100:]]),
            'critical_violations': len([v for v in self.violations if v.level == SafetyLevel.CRITICAL]),
            'emergency_violations': len([v for v in self.violations if v.level == SafetyLevel.EMERGENCY])
        }


class GovernanceLogger:
    """
    Comprehensive logging for governance and auditing.
    Ensures all decisions are traceable and explainable.
    """
    
    def __init__(self, log_file: str = "astroml_governance.log"):
        """
        Initialize governance logger.
        
        Args:
            log_file: Path to log file
        """
        self.log_file = log_file
        self.log_entries = []
    
    def log_decision(
        self,
        satellite_id: int,
        timestamp: float,
        state: Dict[str, Any],
        action: np.ndarray,
        reward: float,
        safety_violations: List[SafetyViolation],
        override_applied: bool,
        reasoning: str
    ):
        """
        Log a decision with full context.
        
        Args:
            satellite_id: ID of satellite making decision
            timestamp: Simulation time
            state: State at decision time
            action: Action taken
            reward: Reward received
            safety_violations: Any safety violations
            override_applied: Whether safety override was used
            reasoning: Explanation of decision
        """
        entry = {
            'satellite_id': satellite_id,
            'timestamp': timestamp,
            'state': {
                'position': state.get('position', np.zeros(3)).tolist(),
                'velocity': state.get('velocity', np.zeros(3)).tolist(),
                'fuel': state.get('fuel', 0.0),
                'task': state.get('task', None)
            },
            'action': action.tolist(),
            'reward': reward,
            'safety_violations': [
                {
                    'level': v.level.name,
                    'constraint': v.constraint,
                    'description': v.description,
                    'current_value': v.current_value,
                    'threshold': v.threshold
                }
                for v in safety_violations
            ],
            'override_applied': override_applied,
            'reasoning': reasoning
        }
        
        self.log_entries.append(entry)
    
    def log_orchestration_decision(
        self,
        timestamp: float,
        task_allocations: Dict[int, Any],
        conflicts_resolved: List[Dict[str, Any]],
        global_reward: float,
        reasoning: str
    ):
        """
        Log global orchestration decisions.
        
        Args:
            timestamp: Simulation time
            task_allocations: Task assignments per satellite
            conflicts_resolved: List of conflicts and resolutions
            global_reward: Global reward
            reasoning: Explanation of orchestration decision
        """
        entry = {
            'type': 'orchestration',
            'timestamp': timestamp,
            'task_allocations': task_allocations,
            'conflicts_resolved': conflicts_resolved,
            'global_reward': global_reward,
            'reasoning': reasoning
        }
        
        self.log_entries.append(entry)
    
    def export_audit_report(self, output_file: str = "audit_report.json"):
        """Export complete audit trail."""
        import json
        
        with open(output_file, 'w') as f:
            json.dump(self.log_entries, f, indent=2)
        
        print(f"Audit report exported to {output_file}")
    
    def get_explainability_report(self, satellite_id: int, start_time: float, end_time: float) -> str:
        """
        Generate human-readable explainability report.
        
        Args:
            satellite_id: Satellite to report on
            start_time: Start of time window
            end_time: End of time window
            
        Returns:
            Formatted report string
        """
        relevant_entries = [
            e for e in self.log_entries
            if e.get('satellite_id') == satellite_id and
            start_time <= e['timestamp'] <= end_time
        ]
        
        report = f"\n{'='*80}\n"
        report += f"EXPLAINABILITY REPORT - Satellite {satellite_id}\n"
        report += f"Time Window: {start_time:.1f}s - {end_time:.1f}s\n"
        report += f"{'='*80}\n\n"
        
        for entry in relevant_entries:
            report += f"Timestamp: {entry['timestamp']:.1f}s\n"
            report += f"Action: {entry['action']}\n"
            report += f"Reward: {entry['reward']:.2f}\n"
            report += f"Safety Overrides: {entry['override_applied']}\n"
            report += f"Reasoning: {entry['reasoning']}\n"
            
            if entry['safety_violations']:
                report += "Safety Violations:\n"
                for v in entry['safety_violations']:
                    report += f"  - [{v['level']}] {v['description']}\n"
            
            report += "\n" + "-"*80 + "\n\n"
        
        return report
