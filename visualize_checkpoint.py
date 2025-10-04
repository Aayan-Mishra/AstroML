#!/usr/bin/env python3
"""
Visualize a trained satellite constellation from a checkpoint file.

This script loads a saved checkpoint and runs a real-time 3D visualization
showing how the trained satellites behave. Perfect for reviewing past training runs!

Usage:
    python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep1000.pt
    python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep1000.pt --episodes 5
    python3 visualize_checkpoint.py --list  # List available checkpoints
"""

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Dict, Any

import torch
import numpy as np

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich import box
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False
    print("Note: Install 'rich' for beautiful CLI: pip install rich")

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from simulation.environment import SatelliteEnvironment

try:
    from simulation.realtime_renderer_nasa import create_realtime_renderer
    RENDERER_AVAILABLE = True
except ImportError:
    try:
        from simulation.realtime_renderer import create_realtime_renderer
        RENDERER_AVAILABLE = True
    except ImportError:
        RENDERER_AVAILABLE = False
        print("Note: Install visualization dependencies: pip install flask-socketio python-socketio")

from agents.ppo_agent import PPOAgent
try:
    from agents.ddpg_agent import DDPGAgent
except ImportError:
    DDPGAgent = None


if RICH_AVAILABLE:
    console = Console()
else:
    # Fallback console for basic print statements
    class FallbackConsole:
        def print(self, *args, **kwargs):
            print(*args)
    console = FallbackConsole()


def print_header():
    """Print beautiful ASCII art header."""
    header = """
╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║        🛰️  CHECKPOINT VISUALIZATION TOOL  🛰️                    ║
║                                                                  ║
║     Visualize trained satellite constellations in real-time     ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
"""
    if RICH_AVAILABLE:
        console.print(header, style="bold cyan")
    else:
        print(header)


def list_checkpoints(checkpoint_dir: str = "checkpoints"):
    """List all available checkpoints."""
    console.print(f"\n📁 Scanning checkpoint directory: [cyan]{checkpoint_dir}[/cyan]\n")
    
    if not os.path.exists(checkpoint_dir):
        console.print(f"[red]❌ Checkpoint directory not found:[/red] {checkpoint_dir}")
        return
    
    # Look for both .pt and .pth files
    checkpoint_files = sorted(list(Path(checkpoint_dir).glob("*.pt")) + list(Path(checkpoint_dir).glob("*.pth")))
    
    if not checkpoint_files:
        console.print(f"[yellow]⚠️  No checkpoint files found in {checkpoint_dir}[/yellow]")
        return
    
    # Create table
    table = Table(
        title=f"📦 Available Checkpoints ({len(checkpoint_files)} found)",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold magenta"
    )
    
    table.add_column("#", style="dim", width=4)
    table.add_column("Filename", style="cyan")
    table.add_column("Size", justify="right", style="yellow")
    table.add_column("Modified", style="green")
    
    for idx, ckpt_path in enumerate(checkpoint_files, 1):
        stat = ckpt_path.stat()
        size_mb = stat.st_size / (1024 * 1024)
        modified = time.strftime("%Y-%m-%d %H:%M", time.localtime(stat.st_mtime))
        
        table.add_row(
            str(idx),
            ckpt_path.name,
            f"{size_mb:.2f} MB",
            modified
        )
    
    console.print(table)
    console.print()


def load_checkpoint(checkpoint_path: str) -> Dict[str, Any]:
    """Load checkpoint and extract metadata."""
    console.print(f"\n📥 Loading checkpoint: [cyan]{checkpoint_path}[/cyan]")
    
    if not os.path.exists(checkpoint_path):
        console.print(f"[red]❌ Checkpoint file not found:[/red] {checkpoint_path}")
        sys.exit(1)
    
    try:
        checkpoint = torch.load(checkpoint_path, map_location='cpu')
        
        # Extract metadata
        metadata = {
            'episode': checkpoint.get('episode', 'unknown'),
            'algorithm': checkpoint.get('algorithm', 'unknown'),
            'num_satellites': checkpoint.get('num_satellites', 'unknown'),
            'reward': checkpoint.get('reward', 'N/A'),
            'coverage': checkpoint.get('coverage', 'N/A'),
        }
        
        console.print("[green]✅ Checkpoint loaded successfully![/green]")
        
        # Display metadata
        info_table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
        info_table.add_column("Key", style="bold cyan")
        info_table.add_column("Value", style="yellow")
        
        info_table.add_row("Episode", str(metadata['episode']))
        info_table.add_row("Algorithm", str(metadata['algorithm']).upper())
        info_table.add_row("Satellites", str(metadata['num_satellites']))
        
        if metadata['reward'] != 'N/A':
            info_table.add_row("Reward", f"{metadata['reward']:.2f}")
        if metadata['coverage'] != 'N/A':
            info_table.add_row("Coverage", f"{metadata['coverage']*100:.1f}%")
        
        console.print(Panel(info_table, title="[bold]Checkpoint Info[/bold]", border_style="cyan"))
        
        return checkpoint
        
    except Exception as e:
        console.print(f"[red]❌ Error loading checkpoint:[/red] {e}")
        sys.exit(1)


def create_agent(checkpoint: Dict[str, Any], env: SatelliteEnvironment):
    """Create and load the appropriate agent from checkpoint."""
    algorithm = checkpoint.get('algorithm', 'ppo').lower()
    
    console.print(f"\n🤖 Creating {algorithm.upper()} agent...")
    
    # Get dimensions from environment
    dummy_obs = env.reset()
    if isinstance(dummy_obs, dict):
        # Multi-agent environment
        obs_dim = list(dummy_obs.values())[0].shape[-1]
    else:
        obs_dim = dummy_obs.shape[-1]
    action_dim = 3  # Default for satellite environment
    
    # Create agent - currently only PPO is supported
    if algorithm == 'ppo':
        agent = PPOAgent(
            state_dim=obs_dim,
            action_dim=action_dim,
            num_satellites=env.num_satellites
        )
    elif algorithm in ['ddpg', 'dqn']:
        console.print(f"⚠️  {algorithm.upper()} support coming soon, using PPO agent")
        agent = PPOAgent(
            state_dim=obs_dim,
            action_dim=action_dim,
            num_satellites=env.num_satellites
        )
    else:
        console.print(f"❌ Unknown algorithm: {algorithm}")
        sys.exit(1)
    
    # Load weights
    if 'policy_state_dict' in checkpoint:
        agent.policy.load_state_dict(checkpoint['policy_state_dict'])
        console.print("✅ Policy weights loaded")
    elif 'model_state_dict' in checkpoint:
        agent.policy.load_state_dict(checkpoint['model_state_dict'])
        console.print("✅ Model weights loaded")
    elif 'actor_state_dict' in checkpoint:
        # Some checkpoints might have actor/critic separate
        agent.policy.load_state_dict(checkpoint['actor_state_dict'])
        console.print("✅ Actor weights loaded")
    else:
        console.print("⚠️  No policy weights found in checkpoint, using random initialization")
    
    agent.policy.eval()  # Set to evaluation mode
    
    return agent


def visualize_episode(
    env: SatelliteEnvironment,
    agent,
    renderer,
    episode_num: int,
    max_steps: int = 500,
    fps: int = 20
):
    """Run and visualize one episode."""
    console.print(f"\n🎬 Episode {episode_num + 1}")
    console.print("─" * 60)
    
    obs = env.reset()
    total_reward = 0
    total_coverage = 0
    steps = 0
    
    for step in range(max_steps):
        # Get actions from agent
        with torch.no_grad():
            if hasattr(agent, 'select_action'):
                # PPO agent
                actions, _ = agent.select_action(torch.FloatTensor(obs))
                actions = actions.cpu().numpy()
            else:
                # DQN or other
                actions = agent.act(obs, training=False)
        
        # Step environment
        next_obs, rewards, dones, info = env.step(actions)
        
        # Update visualization
        for sat_id, state in env.satellite_states.items():
            renderer.update_satellite(
                sat_id=sat_id,
                position=state.position.tolist(),
                velocity=state.velocity.tolist(),
                fuel=state.fuel,
                status='active' if state.fuel > 10 else 'low_fuel'
            )
        
        # Update ground targets
        covered_targets = info.get('covered_targets', [])
        for target_idx, target_pos in enumerate(env.ground_targets):
            is_covered = target_idx in covered_targets
            renderer.update_ground_target(
                target_id=target_idx,
                position=target_pos.tolist(),
                covered=is_covered,
                priority=1.0
            )
        
        # Update communication links
        if 'communication_links' in info:
            for (sat_id1, sat_id2), strength in info['communication_links'].items():
                renderer.update_communication_link(sat_id1, sat_id2, strength)
        
        # Broadcast frame
        renderer.broadcast_frame()
        
        # Accumulate metrics
        total_reward += np.mean(rewards)
        total_coverage += info.get('coverage', 0)
        steps += 1
        
        # Print progress every 50 steps
        if (step + 1) % 50 == 0:
            avg_reward = total_reward / steps
            avg_coverage = (total_coverage / steps) * 100
            console.print(
                f"  Step {step+1:4d} | "
                f"Reward: [yellow]{avg_reward:7.2f}[/yellow] | "
                f"Coverage: [green]{avg_coverage:5.1f}%[/green] | "
                f"Covered: {len(covered_targets)}/{len(env.ground_targets)}"
            )
        
        obs = next_obs
        
        # Control frame rate
        time.sleep(1.0 / fps)
        
        # Check if episode is done
        if np.all(dones):
            break
    
    # Episode summary
    avg_reward = total_reward / steps
    avg_coverage = (total_coverage / steps) * 100
    
    summary_table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    summary_table.add_column("Metric", style="bold cyan")
    summary_table.add_column("Value", style="yellow")
    
    summary_table.add_row("Steps", str(steps))
    summary_table.add_row("Avg Reward", f"{avg_reward:.2f}")
    summary_table.add_row("Avg Coverage", f"{avg_coverage:.1f}%")
    summary_table.add_row("Final Covered", f"{len(covered_targets)}/{len(env.ground_targets)}")
    
    console.print()
    console.print(Panel(
        summary_table,
        title=f"[bold green]Episode {episode_num + 1} Summary[/bold green]",
        border_style="green"
    ))


def main():
    parser = argparse.ArgumentParser(
        description="Visualize trained satellite constellations from checkpoints",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # List available checkpoints
  python3 visualize_checkpoint.py --list
  
  # Visualize a specific checkpoint (1 episode)
  python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep1000.pt
  
  # Run multiple episodes
  python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep1000.pt --episodes 5
  
  # Use custom port
  python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep1000.pt --port 8002
  
  # Custom number of steps per episode
  python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep1000.pt --steps 1000
        """
    )
    
    parser.add_argument(
        '--checkpoint', '-c',
        type=str,
        help='Path to checkpoint file (.pt)'
    )
    parser.add_argument(
        '--list', '-l',
        action='store_true',
        help='List all available checkpoints'
    )
    parser.add_argument(
        '--episodes', '-e',
        type=int,
        default=1,
        help='Number of episodes to visualize (default: 1)'
    )
    parser.add_argument(
        '--steps', '-s',
        type=int,
        default=500,
        help='Maximum steps per episode (default: 500)'
    )
    parser.add_argument(
        '--port', '-p',
        type=int,
        default=8001,
        help='Port for visualization server (default: 8001)'
    )
    parser.add_argument(
        '--fps',
        type=int,
        default=20,
        help='Frames per second (default: 20)'
    )
    parser.add_argument(
        '--checkpoint-dir',
        type=str,
        default='checkpoints',
        help='Directory containing checkpoints (default: checkpoints)'
    )
    
    args = parser.parse_args()
    
    # Print header
    print_header()
    
    # List checkpoints if requested
    if args.list:
        list_checkpoints(args.checkpoint_dir)
        return
    
    # Check if visualization dependencies are available
    if not RENDERER_AVAILABLE:
        console.print("❌ Error: Visualization dependencies not installed")
        console.print("\nPlease install required packages:")
        console.print("  pip install flask-socketio python-socketio\n")
        sys.exit(1)
    
    # Require checkpoint path
    if not args.checkpoint:
        console.print("❌ Error: Please specify a checkpoint file with --checkpoint")
        console.print("\nTip: Use --list to see available checkpoints")
        console.print("\nExample:")
        console.print("  python3 visualize_checkpoint.py --checkpoint checkpoints/ppo_12sats_ep1000.pt\n")
        sys.exit(1)
    
    # Load checkpoint
    checkpoint = load_checkpoint(args.checkpoint)
    
    # Create environment
    num_satellites = checkpoint.get('num_satellites', 12)
    console.print(f"\n🌍 Creating environment with [cyan]{num_satellites}[/cyan] satellites...")
    
    env = SatelliteEnvironment(
        num_satellites=num_satellites,
        max_steps=args.steps
    )
    console.print("[green]✅ Environment created[/green]")
    
    # Create agent
    agent = create_agent(checkpoint, env)
    
    # Create renderer
    console.print(f"\n🎨 Starting real-time renderer on port [cyan]{args.port}[/cyan]...")
    renderer = create_realtime_renderer(port=args.port)
    console.print("[green]✅ Renderer started[/green]")
    
    # Show instructions
    instructions = f"""
[bold cyan]🌐 Visualization Ready![/bold cyan]

Open in your browser:
  [bold yellow]http://localhost:{args.port}[/bold yellow]

📋 What you'll see:
  • Trained satellites acting based on learned policy
  • Real-time coverage of ground targets
  • Communication links between satellites
  • Orbital trails showing satellite paths

🎮 Controls:
  • Mouse: Rotate, zoom, pan camera
  • Buttons: Toggle trails, links, targets

⏸️  Press Ctrl+C to stop visualization
"""
    console.print(Panel(instructions, border_style="cyan", box=box.DOUBLE))
    
    # Wait for user to open browser
    console.print("\n[yellow]⏳ Waiting 5 seconds for you to open the browser...[/yellow]")
    time.sleep(5)
    
    # Run visualization episodes
    try:
        for episode in range(args.episodes):
            visualize_episode(env, agent, renderer, episode, args.steps, args.fps)
            
            if episode < args.episodes - 1:
                console.print("\n[cyan]⏸️  Pausing 3 seconds before next episode...[/cyan]")
                time.sleep(3)
        
        console.print("\n" + "=" * 60)
        console.print("[bold green]✅ Visualization complete![/bold green]")
        console.print("=" * 60 + "\n")
        
        console.print("[yellow]💡 Tip:[/yellow] The server is still running. You can:")
        console.print("  1. Keep the browser open to review the final state")
        console.print("  2. Press Ctrl+C to stop the server")
        console.print("  3. Run again with different episodes: --episodes 10\n")
        
        # Keep server running
        console.print("[dim]Server running... Press Ctrl+C to exit[/dim]")
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        console.print("\n\n[yellow]⏸️  Visualization stopped by user[/yellow]")
        console.print("[green]✅ Goodbye![/green]\n")


if __name__ == "__main__":
    main()
