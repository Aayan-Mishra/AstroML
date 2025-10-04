#!/usr/bin/env python3
"""
Debug Coverage - Check why satellites don't see targets
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from simulation.environment import SatelliteEnvironment
from config.satellite_config import SatelliteConfig
from utils.physics import CoverageCalculator

def debug_coverage():
    """Debug coverage calculations."""
    print("\n" + "="*70)
    print("🔬 DEBUGGING COVERAGE")
    print("="*70)
    
    # Create environment
    sat_config = SatelliteConfig()
    env = SatelliteEnvironment(
        num_satellites=3,
        satellite_config=sat_config,
        max_steps=10
    )
    
    obs_dict = env.reset()
    
    print(f"\n📊 Environment Setup:")
    print(f"  Satellites: {env.num_satellites}")
    print(f"  Ground Targets: {len(env.ground_targets)}")
    print(f"  Earth Radius: {6_371_000:,} m")
    
    # Check satellite positions
    print(f"\n🛰️  Satellite Positions:")
    for sat_id, state in env.satellite_states.items():
        pos = state.position
        r = np.linalg.norm(pos)
        altitude = r - 6_371_000
        print(f"  Sat {sat_id}:")
        print(f"    Position: ({pos[0]/1e6:.1f}, {pos[1]/1e6:.1f}, {pos[2]/1e6:.1f}) Mm")
        print(f"    Distance from center: {r/1e6:.1f} Mm")
        print(f"    Altitude: {altitude/1e3:.1f} km")
    
    # Check ground target positions
    print(f"\n🎯 Ground Target Positions (first 5):")
    for i, target in enumerate(env.ground_targets[:5]):
        r = np.linalg.norm(target)
        lat = np.degrees(np.arcsin(target[2] / r))
        lon = np.degrees(np.arctan2(target[1], target[0]))
        print(f"  Target {i}:")
        print(f"    Position: ({target[0]/1e6:.3f}, {target[1]/1e6:.3f}, {target[2]/1e6:.3f}) Mm")
        print(f"    Distance from center: {r/1e6:.3f} Mm")
        print(f"    Lat/Lon: ({lat:.1f}°, {lon:.1f}°)")
    
    # Test visibility for each pair
    print(f"\n👁️  Visibility Check:")
    calc = CoverageCalculator()
    
    for sat_id, state in env.satellite_states.items():
        visible_count = 0
        for i, target in enumerate(env.ground_targets):
            is_visible = calc.is_target_visible(
                state.position,
                target,
                min_elevation=np.radians(10)
            )
            if is_visible:
                visible_count += 1
                if visible_count <= 3:  # Show first 3
                    print(f"  ✅ Sat {sat_id} can see Target {i}")
        
        if visible_count == 0:
            print(f"  ❌ Sat {sat_id} cannot see any targets")
            
            # Debug first target
            target = env.ground_targets[0]
            los = state.position - target
            los_norm = los / np.linalg.norm(los)
            target_norm = target / np.linalg.norm(target)
            
            dot_product = np.dot(los, target)
            angle_rad = np.arccos(np.clip(
                dot_product / (np.linalg.norm(los) * np.linalg.norm(target)),
                -1.0, 1.0
            ))
            elevation = np.pi/2 - angle_rad
            
            print(f"    Debug for Target 0:")
            print(f"      LOS vector: ({los[0]/1e6:.3f}, {los[1]/1e6:.3f}, {los[2]/1e6:.3f}) Mm")
            print(f"      Angle: {np.degrees(angle_rad):.1f}°")
            print(f"      Elevation: {np.degrees(elevation):.1f}°")
            print(f"      Min required: 10.0°")
        else:
            print(f"  ✅ Sat {sat_id} can see {visible_count}/{len(env.ground_targets)} targets")
    
    # Run a step and check coverage
    print(f"\n📈 Running one step...")
    actions = {sat_id: np.zeros(4) for sat_id in range(env.num_satellites)}
    obs_dict, rewards, dones, info = env.step(actions)
    
    print(f"\n📊 Coverage Results:")
    print(f"  Coverage: {info.get('coverage', 0.0):.4f}")
    print(f"  Covered Targets: {info.get('covered_targets', 0)}/{info.get('total_targets', 0)}")
    print(f"  Coverage Area: {info.get('coverage_area', 0.0)/1e6:.1f} km²")
    
    print("\n" + "="*70 + "\n")

if __name__ == "__main__":
    debug_coverage()
