"""
Unit Tests for AstroML
"""

import unittest
import numpy as np
import torch

from agents.satellite_agent import SatelliteState, BaseSatelliteAgent
from agents.ppo_agent import PPOAgent
from agents.ddpg_agent import DDPGAgent
from utils.physics import OrbitalMechanics, OrbitalState, CollisionDetection
from utils.rewards import RewardFunction
from utils.safety import SafetyConstraints, SafetyLevel
from config.satellite_config import SatelliteConfig
from config.rl_config import PPOConfig, DDPGConfig


class TestOrbitalMechanics(unittest.TestCase):
    """Test orbital mechanics calculations."""
    
    def setUp(self):
        self.orbital_mech = OrbitalMechanics()
    
    def test_gravitational_acceleration(self):
        """Test gravitational acceleration calculation."""
        position = np.array([7_000_000.0, 0.0, 0.0])  # 7000 km from center
        accel = self.orbital_mech.compute_gravitational_acceleration(position)
        
        # Check direction (should point toward Earth)
        self.assertTrue(accel[0] < 0)
        self.assertAlmostEqual(accel[1], 0.0, places=10)
        self.assertAlmostEqual(accel[2], 0.0, places=10)
    
    def test_orbit_propagation(self):
        """Test orbit propagation."""
        state = OrbitalState(
            position=np.array([7_000_000.0, 0.0, 0.0]),
            velocity=np.array([0.0, 7500.0, 0.0]),
            time=0.0
        )
        
        thrust = np.zeros(3)
        mass = 500.0
        dt = 1.0
        
        next_state = self.orbital_mech.propagate_orbit(state, thrust, mass, dt)
        
        # Position should change
        self.assertFalse(np.allclose(next_state.position, state.position))
        # Velocity should change due to gravity
        self.assertFalse(np.allclose(next_state.velocity, state.velocity))
    
    def test_orbital_elements(self):
        """Test orbital elements calculation."""
        state = OrbitalState(
            position=np.array([7_000_000.0, 0.0, 0.0]),
            velocity=np.array([0.0, 7500.0, 0.0]),
            time=0.0
        )
        
        elements = self.orbital_mech.compute_orbital_elements(state)
        
        self.assertIn('semi_major_axis', elements)
        self.assertIn('eccentricity', elements)
        self.assertIn('inclination', elements)
        self.assertTrue(elements['semi_major_axis'] > 0)


class TestCollisionDetection(unittest.TestCase):
    """Test collision detection."""
    
    def setUp(self):
        self.collision_detector = CollisionDetection()
    
    def test_collision_risk(self):
        """Test collision risk calculation."""
        state1 = OrbitalState(
            position=np.array([7_000_000.0, 0.0, 0.0]),
            velocity=np.array([0.0, 7500.0, 0.0]),
            time=0.0
        )
        
        state2 = OrbitalState(
            position=np.array([7_000_100.0, 0.0, 0.0]),  # 100m away
            velocity=np.array([0.0, 7500.0, 0.0]),
            time=0.0
        )
        
        risk = self.collision_detector.check_collision_risk(state1, state2)
        
        self.assertIn('collision_warning', risk)
        self.assertIn('collision_critical', risk)
        self.assertTrue(risk['collision_critical'])  # 100m < 500m threshold


class TestRewardFunction(unittest.TestCase):
    """Test reward function."""
    
    def setUp(self):
        self.reward_fn = RewardFunction()
    
    def test_compute_reward(self):
        """Test reward computation."""
        state = {
            'position': np.array([7_000_000.0, 0.0, 0.0]),
            'velocity': np.array([0.0, 7500.0, 0.0]),
            'fuel': 50.0,
            'task_progress': 0.5
        }
        
        action = np.array([0.1, 0.0, 0.0, 0.0])
        next_state = state.copy()
        
        info = {
            'coverage_area': 1e6,
            'neighbor_distances': [5000.0],
            'min_safe_distance': 500.0,
            'network_connected': True
        }
        
        reward_components = self.reward_fn.compute_reward(state, action, next_state, info)
        
        self.assertIsNotNone(reward_components.total)
        self.assertIsNotNone(reward_components.coverage)
        self.assertIsNotNone(reward_components.fuel_efficiency)


class TestSafetyConstraints(unittest.TestCase):
    """Test safety constraints."""
    
    def setUp(self):
        self.safety = SafetyConstraints()
    
    def test_fuel_constraint(self):
        """Test fuel constraint checking."""
        state = {
            'position': np.array([7_000_000.0, 0.0, 0.0]),
            'fuel': 5.0,  # Low fuel
            'fuel_capacity': 100.0,
            'mass': 500.0
        }
        
        action = np.array([1.0, 0.0, 0.0, 0.0])
        
        is_safe, violations = self.safety.check_all_constraints(
            state, action, [], 0.0
        )
        
        # Should have fuel violation
        fuel_violations = [v for v in violations if v.constraint == 'fuel_reserve']
        self.assertTrue(len(fuel_violations) > 0)


class TestPPOAgent(unittest.TestCase):
    """Test PPO agent."""
    
    def setUp(self):
        self.agent = PPOAgent(
            satellite_id=0,
            state_dim=15,
            action_dim=4,
            config=PPOConfig()
        )
    
    def test_action_selection(self):
        """Test action selection."""
        state = np.random.randn(15).astype(np.float32)
        action, log_prob, value = self.agent.select_action(state)
        
        self.assertEqual(action.shape, (4,))
        self.assertTrue(-1.0 <= action.all() <= 1.0)
    
    def test_save_load(self):
        """Test saving and loading agent."""
        import tempfile
        
        with tempfile.NamedTemporaryFile(suffix='.pth') as f:
            self.agent.save(f.name)
            
            new_agent = PPOAgent(
                satellite_id=0,
                state_dim=15,
                action_dim=4,
                config=PPOConfig()
            )
            new_agent.load(f.name)
            
            # Check that weights are the same
            for p1, p2 in zip(self.agent.policy.parameters(), new_agent.policy.parameters()):
                self.assertTrue(torch.allclose(p1, p2))


class TestDDPGAgent(unittest.TestCase):
    """Test DDPG agent."""
    
    def setUp(self):
        self.agent = DDPGAgent(
            satellite_id=0,
            state_dim=15,
            action_dim=4,
            config=DDPGConfig()
        )
    
    def test_action_selection(self):
        """Test action selection."""
        state = np.random.randn(15).astype(np.float32)
        action = self.agent.select_action(state, deterministic=True)
        
        self.assertEqual(action.shape, (4,))


if __name__ == '__main__':
    unittest.main()
