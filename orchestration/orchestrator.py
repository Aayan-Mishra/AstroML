"""
Global Orchestration Layer
Centralized AI controller for multi-satellite coordination.
"""

import numpy as np
import torch
from typing import Dict, List, Any, Tuple
from agents.satellite_agent import SatelliteState, BaseSatelliteAgent
from utils.physics import OrbitalMechanics, CollisionDetection, OrbitalState
from utils.rewards import RewardFunction
from utils.safety import SafetyConstraints, SafetyLevel, GovernanceLogger
from utils.logger import PerformanceLogger


class AstroMLOrchestrator:
    """
    Global orchestration system for satellite constellation.
    
    Responsibilities:
    - Coordinate multiple satellite agents
    - Resolve conflicts between satellites
    - Assign tasks dynamically
    - Monitor safety constraints
    - Optimize global objectives
    """
    
    def __init__(
        self,
        num_satellites: int,
        agents: List[BaseSatelliteAgent],
        orbital_mechanics: OrbitalMechanics,
        reward_function: RewardFunction,
        safety_constraints: SafetyConstraints,
        governance_logger: GovernanceLogger
    ):
        """
        Initialize global orchestrator.
        
        Args:
            num_satellites: Number of satellites in constellation
            agents: List of satellite agents
            orbital_mechanics: Physics calculator
            reward_function: Multi-objective reward function
            safety_constraints: Safety checker
            governance_logger: Governance and audit logger
        """
        self.num_satellites = num_satellites
        self.agents = agents
        self.orbital_mechanics = orbital_mechanics
        self.reward_function = reward_function
        self.safety_constraints = safety_constraints
        self.governance_logger = governance_logger
        
        # Collision detector
        self.collision_detector = CollisionDetection()
        
        # Satellite states
        self.satellite_states: Dict[int, SatelliteState] = {}
        
        # Task assignments
        self.task_assignments: Dict[int, Any] = {}
        
        # Global statistics
        self.total_steps = 0
        self.conflicts_resolved = 0
        self.safety_overrides = 0
    
    def step(
        self,
        states: Dict[int, SatelliteState],
        dt: float = 1.0
    ) -> Dict[str, Any]:
        """
        Execute one orchestration step.
        
        Args:
            states: Current states of all satellites
            dt: Time step
            
        Returns:
            Dictionary with actions, rewards, and metrics
        """
        self.satellite_states = states
        self.total_steps += 1
        
        # 1. Detect conflicts and safety violations
        conflicts, safety_violations = self._detect_conflicts_and_violations(states)
        
        # 2. Get proposed actions from agents
        proposed_actions = self._get_agent_actions(states)
        
        # 3. Resolve conflicts and apply safety overrides
        safe_actions = self._resolve_conflicts_and_ensure_safety(
            proposed_actions,
            conflicts,
            safety_violations
        )
        
        # 4. Compute rewards
        rewards = self._compute_rewards(states, safe_actions)
        
        # 5. Assign/reassign tasks
        task_updates = self._update_task_assignments(states, rewards)
        
        # 6. Log decisions for governance
        self._log_orchestration_decisions(
            states,
            safe_actions,
            rewards,
            conflicts,
            safety_violations,
            task_updates
        )
        
        return {
            'actions': safe_actions,
            'rewards': rewards,
            'conflicts': conflicts,
            'safety_violations': safety_violations,
            'task_assignments': task_updates,
            'total_steps': self.total_steps,
            'conflicts_resolved': self.conflicts_resolved,
            'safety_overrides': self.safety_overrides
        }
    
    def _detect_conflicts_and_violations(
        self,
        states: Dict[int, SatelliteState]
    ) -> Tuple[List[Dict], Dict[int, List]]:
        """
        Detect conflicts between satellites and safety violations.
        
        Returns:
            (conflicts, violations_per_satellite)
        """
        conflicts = []
        violations = {}
        
        # Check all pairs of satellites for potential conflicts
        sat_ids = list(states.keys())
        for i, sat_id_1 in enumerate(sat_ids):
            for sat_id_2 in sat_ids[i+1:]:
                state_1 = states[sat_id_1]
                state_2 = states[sat_id_2]
                
                # Convert to orbital states
                orbital_state_1 = OrbitalState(
                    position=state_1.position,
                    velocity=state_1.velocity,
                    time=self.total_steps
                )
                orbital_state_2 = OrbitalState(
                    position=state_2.position,
                    velocity=state_2.velocity,
                    time=self.total_steps
                )
                
                # Check collision risk
                risk = self.collision_detector.check_collision_risk(
                    orbital_state_1, orbital_state_2
                )
                
                if risk['collision_warning'] or risk['collision_critical']:
                    conflicts.append({
                        'satellite_1': sat_id_1,
                        'satellite_2': sat_id_2,
                        'type': 'collision_risk',
                        'severity': 'critical' if risk['collision_critical'] else 'warning',
                        'distance': risk['current_distance'],
                        'time_to_ca': risk['time_to_closest_approach']
                    })
        
        # Check individual satellite safety constraints
        for sat_id, state in states.items():
            # Get neighbor states
            neighbor_states = [
                s.to_dict() for sid, s in states.items() if sid != sat_id
            ]
            
            # Dummy action for constraint checking
            dummy_action = np.zeros(4)
            
            is_safe, sat_violations = self.safety_constraints.check_all_constraints(
                state.to_dict(),
                dummy_action,
                neighbor_states,
                float(self.total_steps)
            )
            
            if sat_violations:
                violations[sat_id] = sat_violations
        
        return conflicts, violations
    
    def _get_agent_actions(
        self,
        states: Dict[int, SatelliteState]
    ) -> Dict[int, np.ndarray]:
        """Get proposed actions from all agents."""
        actions = {}
        
        for sat_id, state in states.items():
            agent = self.agents[sat_id]
            
            # Build full observation including neighbor info
            observation = self._build_observation(sat_id, states)
            
            # Get action from agent (deterministic=False for exploration)
            if hasattr(agent, 'select_action'):
                action_data = agent.select_action(observation, deterministic=False)
                if isinstance(action_data, tuple):
                    action = action_data[0]  # PPO returns (action, log_prob, value)
                else:
                    action = action_data
            else:
                action = np.zeros(4)  # Fallback
            
            actions[sat_id] = action
        
        return actions
    
    def _build_observation(self, sat_id: int, states: Dict[int, SatelliteState], max_neighbors: int = 2) -> np.ndarray:
        """
        Build full observation for a satellite including neighbor info.
        
        Args:
            sat_id: Satellite ID
            states: All satellite states
            max_neighbors: Maximum number of neighbors to include
            
        Returns:
            Full observation vector (16 dimensions)
        """
        state = states[sat_id]
        
        # Base observation (8 dims)
        base_obs = state.to_observation(normalize=True)
        
        # Get neighbor info (8 dims)
        neighbor_info = self._get_neighbor_info(sat_id, states, max_neighbors)
        
        # Concatenate
        full_obs = np.concatenate([base_obs, neighbor_info])
        
        return full_obs.astype(np.float32)
    
    def _get_neighbor_info(self, sat_id: int, states: Dict[int, SatelliteState], max_neighbors: int = 2) -> np.ndarray:
        """Get information about neighboring satellites."""
        state = states[sat_id]
        
        # Find closest neighbors
        distances = []
        for other_id, other_state in states.items():
            if other_id != sat_id:
                dist = np.linalg.norm(state.position - other_state.position)
                distances.append((dist, other_id))
        
        distances.sort()
        
        # Get info for closest neighbors
        neighbor_info = []
        for i in range(min(max_neighbors, len(distances))):
            _, other_id = distances[i]
            other_state = states[other_id]
            
            # Relative position and distance
            rel_pos = (other_state.position - state.position) / 1e6
            neighbor_info.extend(rel_pos)
            neighbor_info.append(distances[i][0] / 1e6)
        
        # Pad if fewer neighbors
        while len(neighbor_info) < max_neighbors * 4:
            neighbor_info.append(0.0)
        
        return np.array(neighbor_info[:max_neighbors * 4])
    
    def _resolve_conflicts_and_ensure_safety(
        self,
        proposed_actions: Dict[int, np.ndarray],
        conflicts: List[Dict],
        violations: Dict[int, List]
    ) -> Dict[int, np.ndarray]:
        """
        Resolve conflicts and override unsafe actions.
        
        Returns:
            Safe actions for all satellites
        """
        safe_actions = proposed_actions.copy()
        
        # Handle conflicts
        for conflict in conflicts:
            sat_id_1 = conflict['satellite_1']
            sat_id_2 = conflict['satellite_2']
            
            if conflict['severity'] == 'critical':
                # Override both satellites to move apart
                state_1 = self.satellite_states[sat_id_1]
                state_2 = self.satellite_states[sat_id_2]
                
                # Compute avoidance vector
                direction = state_1.position - state_2.position
                direction = direction / (np.linalg.norm(direction) + 1e-6)
                
                # Apply conservative avoidance thrust
                safe_actions[sat_id_1][:3] = direction * 0.3
                safe_actions[sat_id_2][:3] = -direction * 0.3
                
                self.conflicts_resolved += 1
                self.safety_overrides += 2
        
        # Handle individual violations
        for sat_id, sat_violations in violations.items():
            # Check if any critical or emergency violations
            has_critical = any(
                v.level in [SafetyLevel.CRITICAL, SafetyLevel.EMERGENCY]
                for v in sat_violations
            )
            
            if has_critical:
                # Get safe action override
                state = self.satellite_states[sat_id]
                neighbor_states = [
                    s.to_dict() for sid, s in self.satellite_states.items()
                    if sid != sat_id
                ]
                
                safe_action = self.safety_constraints.get_safe_action(
                    state.to_dict(),
                    safe_actions[sat_id],
                    neighbor_states
                )
                
                safe_actions[sat_id] = safe_action
                self.safety_overrides += 1
        
        return safe_actions
    
    def _compute_rewards(
        self,
        states: Dict[int, SatelliteState],
        actions: Dict[int, np.ndarray]
    ) -> Dict[int, float]:
        """Compute rewards for all satellites."""
        rewards = {}
        
        for sat_id, state in states.items():
            action = actions[sat_id]
            
            # Dummy next state (would be computed by environment)
            next_state = state.to_dict()
            
            # Compute coverage info
            info = {
                'coverage_area': 1e6,  # Placeholder
                'visible_targets': [],
                'neighbor_distances': [
                    np.linalg.norm(state.position - s.position)
                    for sid, s in states.items() if sid != sat_id
                ],
                'min_safe_distance': 500.0,
                'network_connected': True,
                'num_comm_links': len(states) - 1
            }
            
            # Compute reward
            reward_components = self.reward_function.compute_reward(
                state.to_dict(),
                action,
                next_state,
                info
            )
            
            rewards[sat_id] = reward_components.total
        
        return rewards
    
    def _update_task_assignments(
        self,
        states: Dict[int, SatelliteState],
        rewards: Dict[int, float]
    ) -> Dict[int, Any]:
        """
        Dynamically assign/reassign tasks based on performance.
        
        Returns:
            Updated task assignments
        """
        # Simple task assignment strategy
        # In practice, would use optimization or auction mechanisms
        
        task_updates = {}
        
        for sat_id, state in states.items():
            # Assign task based on position and current performance
            if state.active_task is None or state.task_progress > 0.9:
                # Assign new task
                new_task = np.random.choice(['imaging', 'relay', 'monitoring'])
                task_updates[sat_id] = {
                    'task': new_task,
                    'priority': np.random.uniform(0.5, 1.0),
                    'assigned_at': self.total_steps
                }
        
        self.task_assignments.update(task_updates)
        
        return task_updates
    
    def _log_orchestration_decisions(
        self,
        states: Dict[int, SatelliteState],
        actions: Dict[int, np.ndarray],
        rewards: Dict[int, float],
        conflicts: List[Dict],
        violations: Dict[int, List],
        task_updates: Dict[int, Any]
    ):
        """Log orchestration decisions for governance."""
        reasoning = f"Orchestration step {self.total_steps}: "
        reasoning += f"{len(conflicts)} conflicts detected, "
        reasoning += f"{sum(len(v) for v in violations.values())} violations found, "
        reasoning += f"{len(task_updates)} tasks updated"
        
        self.governance_logger.log_orchestration_decision(
            timestamp=float(self.total_steps),
            task_allocations={k: v['task'] if isinstance(v, dict) else v 
                            for k, v in task_updates.items()},
            conflicts_resolved=[{
                'type': c['type'],
                'severity': c['severity'],
                'satellites': [c['satellite_1'], c['satellite_2']]
            } for c in conflicts],
            global_reward=sum(rewards.values()),
            reasoning=reasoning
        )
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get orchestration statistics."""
        return {
            'total_steps': self.total_steps,
            'conflicts_resolved': self.conflicts_resolved,
            'safety_overrides': self.safety_overrides,
            'active_satellites': len(self.satellite_states),
            'safety_stats': self.safety_constraints.get_statistics()
        }
