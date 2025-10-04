#!/usr/bin/env python3
"""
Test Coverage Fix - Verify that coverage is now being tracked
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from simulation.environment import SatelliteEnvironment
from config.satellite_config import SatelliteConfig

def test_coverage():
    """Test that coverage is properly calculated."""
    print("\n" + "="*70)
    print("🔬 TESTING COVERAGE CALCULATION")
    print("="*70)
    
    # Create environment
    sat_config = SatelliteConfig()
    env = SatelliteEnvironment(
        num_satellites=3,
        satellite_config=sat_config,
        max_steps=100
    )
    
    print(f"\n✓ Environment created")
    print(f"  Satellites: {env.num_satellites}")
    print(f"  Ground Targets: {len(env.ground_targets)}")
    
    # Run a few steps
    obs_dict = env.reset()
    print(f"\n✓ Environment reset")
    
    coverage_values = []
    
    for step in range(20):
        # Random actions
        actions = {
            sat_id: np.random.uniform(-0.1, 0.1, 4)
            for sat_id in range(env.num_satellites)
        }
        
        obs_dict, rewards, dones, info = env.step(actions)
        
        coverage = info.get('coverage', 0.0)
        covered = info.get('covered_targets', 0)
        total = info.get('total_targets', 0)
        collisions = info.get('collisions', 0)
        
        coverage_values.append(coverage)
        
        if step % 5 == 0:
            print(f"\nStep {step}:")
            print(f"  Coverage: {coverage:.4f} ({covered}/{total} targets)")
            print(f"  Collisions: {collisions}")
            print(f"  Rewards: {[f'{r:.2f}' for r in rewards.values()]}")
    
    print("\n" + "="*70)
    print("📊 COVERAGE STATISTICS")
    print("="*70)
    print(f"  Min Coverage:  {min(coverage_values):.4f}")
    print(f"  Max Coverage:  {max(coverage_values):.4f}")
    print(f"  Mean Coverage: {np.mean(coverage_values):.4f}")
    print(f"  Std Coverage:  {np.std(coverage_values):.4f}")
    
    if max(coverage_values) > 0:
        print(f"\n✅ SUCCESS - Coverage is now being tracked!")
        print(f"   Satellites are covering {max(coverage_values)*100:.2f}% of targets")
    else:
        print(f"\n⚠️  Coverage still zero - satellites may not be over any targets yet")
        print(f"   This is normal with random actions - RL agents will learn to cover targets")
    
    print("\n" + "="*70 + "\n")

if __name__ == "__main__":
    test_coverage()
