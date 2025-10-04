#!/usr/bin/env python3
"""
NASA-Grade Real-time 3D Visualization Demo
Mission Control quality interface with professional HUD
"""

import sys
import time
import numpy as np
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from simulation.environment import SatelliteEnvironment
from simulation.realtime_renderer_nasa import create_realtime_renderer


def print_mission_header():
    """Print NASA-style mission header"""
    print("\n" + "=" * 70)
    print("  🚀 NASA ASTROML - MISSION CONTROL VISUALIZATION")
    print("=" * 70)
    print("\n  Mission Objective: Real-time constellation tracking & visualization")
    print("  System Status: OPERATIONAL")
    print("  Render Engine: NASA-GRADE 3D INTERFACE")
    print("\n" + "=" * 70 + "\n")


def main():
    print_mission_header()
    
    # Initialize environment
    print("📡 Initializing satellite constellation...")
    env = SatelliteEnvironment(num_satellites=6, max_steps=1000)
    print("✅ Constellation initialized: 6 satellites deployed\n")
    
    # Create NASA-grade renderer
    print("🎨 Starting NASA-grade Mission Control interface...")
    renderer = create_realtime_renderer(port=5001)
    
    print("\n" + "=" * 70)
    print("  🌐 MISSION CONTROL IS LIVE!")
    print("=" * 70)
    print("\n  Open in your browser: http://localhost:5001")
    print("\n  📋 Interface Features:")
    print("     • Real-time telemetry data")
    print("     • Mission statistics dashboard  ")
    print("     • Professional HUD overlay")
    print("     • NASA-style color scheme")
    print("     • Smooth animations & effects")
    print("\n  🎮 Controls:")
    print("     • Mouse: Rotate, zoom, pan camera")
    print("     • Buttons: Toggle trails, links, targets, panels")
    print("\n  ⏸️  Press Ctrl+C to terminate mission")
    print("\n" + "=" * 70 + "\n")
    
    # Wait for user to open browser
    print("⏳ Waiting 5 seconds for Mission Control connection...")
    time.sleep(5)
    
    # Initialize simulation
    obs = env.reset()
    step_count = 0
    
    print("\n🎬 Starting real-time mission simulation...\n")
    
    try:
        while True:
            # Random actions for demo
            actions = {
                sat_id: np.random.randn(3) * 0.1 
                for sat_id in env.satellite_states.keys()
            }
            
            # Step environment
            obs, rewards, dones, info = env.step(actions)
            
            # Update satellites
            for sat_id, state in env.satellite_states.items():
                renderer.update_satellite(
                    sat_id=sat_id,
                    position=state.position.tolist(),
                    velocity=state.velocity.tolist(),
                    fuel=state.fuel,
                    status='active' if state.fuel > 10 else 'low_fuel'
                )
            
            # Calculate coverage
            covered_targets = set()
            for sat_id, state in env.satellite_states.items():
                for target_idx, target_pos in enumerate(env.ground_targets):
                    distance = np.linalg.norm(state.position - target_pos)
                    if distance < env.visibility_range:
                        covered_targets.add(target_idx)
            
            # Update ground targets
            for target_idx, target_pos in enumerate(env.ground_targets):
                is_covered = target_idx in covered_targets
                renderer.update_ground_target(
                    target_id=target_idx,
                    position=target_pos.tolist(),
                    covered=is_covered,
                    priority=1.0
                )
            
            # Update communication links
            sat_ids = list(env.satellite_states.keys())
            for i, sat_id1 in enumerate(sat_ids):
                for sat_id2 in sat_ids[i+1:]:
                    state1 = env.satellite_states[sat_id1]
                    state2 = env.satellite_states[sat_id2]
                    distance = np.linalg.norm(state1.position - state2.position)
                    
                    if distance < env.communication_range:
                        strength = 1.0 - (distance / env.communication_range)
                        renderer.update_communication_link(sat_id1, sat_id2, strength)
            
            # Broadcast frame
            renderer.broadcast_frame()
            
            # Print status every 50 steps
            step_count += 1
            if step_count % 50 == 0:
                coverage = len(covered_targets) / len(env.ground_targets) * 100
                print(f"  Step {step_count:4d} | "
                      f"Coverage: {coverage:5.1f}% | "
                      f"Covered: {len(covered_targets)}/{len(env.ground_targets)} | "
                      f"Links: {len([1 for i, s1 in enumerate(sat_ids) for s2 in sat_ids[i+1:] if np.linalg.norm(env.satellite_states[s1].position - env.satellite_states[s2].position) < env.communication_range])}")
            
            # Control frame rate (~20 FPS)
            time.sleep(0.05)
            
    except KeyboardInterrupt:
        print("\n\n" + "=" * 70)
        print("  ⏸️  MISSION TERMINATED BY GROUND CONTROL")
        print("=" * 70)
        print(f"\n  Mission Duration: {step_count * 0.05:.1f} seconds")
        print(f"  Total Frames: {step_count}")
        print("\n  ✅ All systems nominal")
        print("  ✅ Constellation tracking complete")
        print("\n" + "=" * 70 + "\n")


if __name__ == "__main__":
    main()
