#!/usr/bin/env python3
"""
Verification Script for AstroML System
Runs comprehensive checks to verify system functionality.
"""

import sys
import numpy as np
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

def check_imports():
    """Check that all modules can be imported."""
    print("\n" + "="*70)
    print("CHECKING IMPORTS...")
    print("="*70)
    
    try:
        # Core modules
        from config import satellite_config, rl_config, env_config
        print("✓ Config modules imported successfully")
        
        # Utils
        from utils.physics import OrbitalMechanics, CollisionDetection
        from utils.rewards import RewardFunction
        from utils.safety import SafetyConstraints
        from utils.logger import PerformanceLogger
        from utils.metrics import MetricsCalculator
        print("✓ Utils modules imported successfully")
        
        # Agents
        from agents.ppo_agent import PPOAgent
        from agents.ddpg_agent import DDPGAgent
        print("✓ Agent modules imported successfully")
        
        # Orchestration
        from orchestration.orchestrator import AstroMLOrchestrator
        print("✓ Orchestration module imported successfully")
        
        # Simulation
        from simulation.environment import SatelliteEnvironment
        from simulation.visualizer_3d import Visualizer3D
        print("✓ Simulation modules imported successfully")
        
        return True
    except Exception as e:
        print(f"✗ Import failed: {e}")
        return False

def check_physics():
    """Check physics calculations."""
    print("\n" + "="*70)
    print("CHECKING PHYSICS ENGINE...")
    print("="*70)
    
    try:
        from utils.physics import OrbitalMechanics, CollisionDetection
        
        # Test orbital mechanics
        mechanics = OrbitalMechanics()
        
        # LEO position and velocity
        position = np.array([7000e3, 0.0, 0.0])
        velocity = np.array([0.0, 7500.0, 0.0])
        
        # Propagate orbit
        new_pos, new_vel = mechanics.propagate_orbit(position, velocity, dt=60.0)
        
        # Check conservation of energy (roughly)
        r1 = np.linalg.norm(position)
        r2 = np.linalg.norm(new_pos)
        v1 = np.linalg.norm(velocity)
        v2 = np.linalg.norm(new_vel)
        
        E1 = 0.5 * v1**2 - mechanics.mu / r1
        E2 = 0.5 * v2**2 - mechanics.mu / r2
        
        energy_error = abs((E2 - E1) / E1)
        
        print(f"  Initial energy: {E1:.2e} J/kg")
        print(f"  Final energy: {E2:.2e} J/kg")
        print(f"  Energy error: {energy_error*100:.4f}%")
        
        if energy_error < 0.01:  # Less than 1% error
            print("✓ Physics engine working correctly")
            return True
        else:
            print("✗ Physics energy conservation issue")
            return False
            
    except Exception as e:
        print(f"✗ Physics check failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_agents():
    """Check agent initialization."""
    print("\n" + "="*70)
    print("CHECKING AGENTS...")
    print("="*70)
    
    try:
        from agents.ppo_agent import PPOAgent
        from agents.ddpg_agent import DDPGAgent
        from config.rl_config import PPOConfig, DDPGConfig
        
        # Test PPO agent
        ppo_config = PPOConfig()
        ppo_agent = PPOAgent(
            state_dim=12,
            action_dim=3,
            config=ppo_config
        )
        print("✓ PPO agent initialized successfully")
        
        # Test DDPG agent
        ddpg_config = DDPGConfig()
        ddpg_agent = DDPGAgent(
            state_dim=12,
            action_dim=3,
            config=ddpg_config
        )
        print("✓ DDPG agent initialized successfully")
        
        # Test action selection
        test_state = np.random.randn(12)
        
        ppo_action = ppo_agent.select_action(test_state, deterministic=False)
        print(f"  PPO action shape: {ppo_action.shape}")
        
        ddpg_action = ddpg_agent.select_action(test_state, deterministic=False)
        print(f"  DDPG action shape: {ddpg_action.shape}")
        
        if ppo_action.shape[0] == 3 and ddpg_action.shape[0] == 3:
            print("✓ Agents producing correct action dimensions")
            return True
        else:
            print("✗ Action dimension mismatch")
            return False
            
    except Exception as e:
        print(f"✗ Agent check failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_environment():
    """Check environment functionality."""
    print("\n" + "="*70)
    print("CHECKING ENVIRONMENT...")
    print("="*70)
    
    try:
        from simulation.environment import SatelliteEnvironment
        from config.env_config import EnvironmentConfig
        
        env_config = EnvironmentConfig()
        env = SatelliteEnvironment(num_satellites=3, config=env_config)
        
        print(f"  Observation space: {env.observation_space.shape}")
        print(f"  Action space: {env.action_space.shape}")
        
        # Test reset
        obs = env.reset()
        print(f"  Reset observation shape: {obs.shape}")
        
        # Test step
        action = env.action_space.sample()
        obs, reward, done, info = env.step(action)
        
        print(f"  Step observation shape: {obs.shape}")
        print(f"  Reward: {reward:.4f}")
        print(f"  Done: {done}")
        print(f"  Info keys: {list(info.keys())}")
        
        print("✓ Environment working correctly")
        return True
        
    except Exception as e:
        print(f"✗ Environment check failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_safety():
    """Check safety constraints."""
    print("\n" + "="*70)
    print("CHECKING SAFETY SYSTEM...")
    print("="*70)
    
    try:
        from utils.safety import SafetyConstraints
        from config.satellite_config import SatelliteConfig
        
        sat_config = SatelliteConfig()
        safety = SafetyConstraints(sat_config)
        
        # Test state
        test_state = {
            'position': np.array([7000e3, 0, 0]),
            'velocity': np.array([0, 7500, 0]),
            'fuel': 50.0,
            'altitude': 600e3
        }
        
        # Test unsafe action (high thrust)
        unsafe_action = np.array([10.0, 5.0, 5.0])  # Too high
        
        safe_action = safety.get_safe_action(test_state, unsafe_action)
        
        print(f"  Unsafe action: {unsafe_action}")
        print(f"  Safe action: {safe_action}")
        
        # Check state
        violations = safety.check_state(test_state)
        print(f"  State violations: {len(violations)}")
        
        if len(violations) == 0:
            print("✓ Safety system working correctly")
            return True
        else:
            print(f"✗ Unexpected violations: {violations}")
            return False
            
    except Exception as e:
        print(f"✗ Safety check failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_metrics():
    """Check metrics calculation."""
    print("\n" + "="*70)
    print("CHECKING METRICS SYSTEM...")
    print("="*70)
    
    try:
        from utils.metrics import MetricsCalculator
        
        calc = MetricsCalculator()
        
        # Test data
        satellite_positions = [
            np.array([7000e3, 0, 0]),
            np.array([0, 7000e3, 0]),
            np.array([0, 0, 7000e3])
        ]
        
        fuel_levels = [90.0, 85.0, 80.0]
        ground_targets = [np.array([6371e3, 0, 0])]
        
        # Compute metrics
        metrics = calc.compute_system_metrics(
            satellite_positions=satellite_positions,
            fuel_levels=fuel_levels,
            ground_targets=ground_targets,
            initial_fuel=100.0
        )
        
        print(f"  Coverage efficiency: {metrics.coverage_efficiency*100:.2f}%")
        print(f"  Fuel remaining: {metrics.fuel_remaining_percentage*100:.2f}%")
        print(f"  Avg separation: {metrics.avg_min_separation_distance/1000:.2f} km")
        
        # Generate report
        report = calc.get_summary_report()
        print("\n" + report)
        
        print("✓ Metrics system working correctly")
        return True
        
    except Exception as e:
        print(f"✗ Metrics check failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def run_integration_test():
    """Run a quick integration test."""
    print("\n" + "="*70)
    print("RUNNING INTEGRATION TEST...")
    print("="*70)
    
    try:
        from simulation.environment import SatelliteEnvironment
        from agents.ppo_agent import PPOAgent
        from config.rl_config import PPOConfig
        from config.env_config import EnvironmentConfig
        
        # Create environment
        env_config = EnvironmentConfig()
        env = SatelliteEnvironment(num_satellites=2, config=env_config)
        
        # Create agent
        ppo_config = PPOConfig()
        agent = PPOAgent(
            state_dim=env.observation_space.shape[0],
            action_dim=env.action_space.shape[0],
            config=ppo_config
        )
        
        # Run a few steps
        obs = env.reset()
        total_reward = 0
        
        print("  Running 10 environment steps...")
        for step in range(10):
            action = agent.select_action(obs, deterministic=False)
            obs, reward, done, info = env.step(action)
            total_reward += reward
            
            if done:
                obs = env.reset()
        
        print(f"  Total reward over 10 steps: {total_reward:.4f}")
        print("✓ Integration test passed")
        return True
        
    except Exception as e:
        print(f"✗ Integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all verification checks."""
    print("\n")
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║        AstroML SYSTEM VERIFICATION SUITE                          ║")
    print("╚════════════════════════════════════════════════════════════════════╝")
    
    results = {}
    
    # Run all checks
    results['imports'] = check_imports()
    results['physics'] = check_physics()
    results['agents'] = check_agents()
    results['environment'] = check_environment()
    results['safety'] = check_safety()
    results['metrics'] = check_metrics()
    results['integration'] = run_integration_test()
    
    # Summary
    print("\n" + "="*70)
    print("VERIFICATION SUMMARY")
    print("="*70)
    
    passed = sum(results.values())
    total = len(results)
    
    for check, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {check.capitalize():20s} {status}")
    
    print("\n" + "-"*70)
    print(f"  TOTAL: {passed}/{total} checks passed ({passed/total*100:.1f}%)")
    print("="*70)
    
    if passed == total:
        print("\n🎉 ALL CHECKS PASSED! System is ready to use.")
        print("\nNext steps:")
        print("  1. Run training: python train.py --algorithm ppo")
        print("  2. Run demo: python simulation/demo.py --visualize")
        print("  3. Run tests: pytest tests/")
        return 0
    else:
        print("\n⚠️  Some checks failed. Please review the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
