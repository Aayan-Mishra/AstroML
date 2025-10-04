#!/usr/bin/env python3
"""
Real-time 3D Visualization Demo
Shows satellites orbiting Earth with realistic textures and models
"""

import numpy as np
import time
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from simulation.environment import SatelliteEnvironment
from simulation.realtime_renderer import create_realtime_renderer
from config.satellite_config import SatelliteConfig


def demo_realtime_visualization():
    """Demo real-time satellite visualization"""
    print("\n" + "="*70)
    print("🌍 Real-time 3D Satellite Visualization")
    print("="*70)
    
    # Create environment
    print("\n📡 Initializing satellite constellation...")
    sat_config = SatelliteConfig()
    env = SatelliteEnvironment(
        num_satellites=6,
        satellite_config=sat_config,
        max_steps=1000
    )
    
    obs = env.reset()
    
    # Create real-time renderer
    print("🎨 Starting real-time renderer...")
    renderer = create_realtime_renderer(port=8001)
    
    print("\n" + "="*70)
    print("✅ Visualization Ready!")
    print("="*70)
    print("\n🌐 Open in your browser:")
    print("   http://localhost:8001")
    print("\n📋 Features:")
    print("   • Realistic Earth with continents and clouds")
    print("   • Detailed satellite models with solar panels")
    print("   • Real-time orbital motion")
    print("   • Live coverage tracking")
    print("   • Communication link visualization")
    print("   • Interactive camera controls")
    print("\n🎮 Controls:")
    print("   • Mouse: Rotate, zoom, pan camera")
    print("   • Buttons: Toggle trails, links, targets, grid")
    print("\n⏸️  Press Ctrl+C to stop simulation")
    print("="*70 + "\n")
    
    time.sleep(2)  # Give time for browser to open
    
    # Simulation loop
    step = 0
    try:
        while True:
            # Random actions for demo
            actions = {
                sat_id: np.random.randn(4) * 0.05
                for sat_id in range(env.num_satellites)
            }
            
            # Step environment
            obs, rewards, dones, info = env.step(actions)
            
            # Update renderer with satellite states
            for sat_id, state in env.satellite_states.items():
                status = 'maneuvering' if np.linalg.norm(actions[sat_id][:3]) > 0.01 else 'active'
                renderer.update_satellite(
                    sat_id=sat_id,
                    position=state.position,
                    velocity=state.velocity,
                    fuel=state.fuel,
                    status=status
                )
            
            # Update ground targets
            covered_targets = set()
            for sat_id, state in env.satellite_states.items():
                for target_idx, target_pos in enumerate(env.ground_targets):
                    if env.coverage_calculator.is_target_visible(
                        state.position, target_pos, min_elevation=np.radians(10)
                    ):
                        covered_targets.add(target_idx)
            
            for target_idx, target_pos in enumerate(env.ground_targets):
                is_covered = target_idx in covered_targets
                renderer.update_ground_target(
                    target_id=target_idx,
                    position=target_pos,
                    covered=is_covered,
                    priority=1.0
                )
            
            # Add communication links (simple distance-based)
            sat_positions = {sid: s.position for sid, s in env.satellite_states.items()}
            for sid1, pos1 in sat_positions.items():
                for sid2, pos2 in sat_positions.items():
                    if sid1 < sid2:
                        dist = np.linalg.norm(pos1 - pos2)
                        if dist < env.satellite_config.communication_range:
                            strength = 1.0 - (dist / env.satellite_config.communication_range)
                            renderer.update_communication_link(sid1, sid2, strength)
            
            # Broadcast frame
            renderer.broadcast_frame()
            
            # Print progress
            if step % 50 == 0:
                coverage = len(covered_targets) / len(env.ground_targets) * 100
                print(f"Step {step:4d} | "
                      f"Coverage: {coverage:5.1f}% | "
                      f"Covered: {len(covered_targets)}/{len(env.ground_targets)} | "
                      f"Links: {len([1 for sid1 in sat_positions for sid2 in sat_positions if sid1 < sid2 and np.linalg.norm(sat_positions[sid1] - sat_positions[sid2]) < env.satellite_config.communication_range])}")
            
            step += 1
            
            # Small delay to control frame rate
            time.sleep(0.05)  # ~20 FPS
            
            if dones.get('__all__', False):
                obs = env.reset()
                print("\n🔄 Episode complete, resetting...\n")
    
    except KeyboardInterrupt:
        print("\n\n🛑 Stopping simulation...")
        print("✅ Demo complete!\n")


if __name__ == "__main__":
    demo_realtime_visualization()
