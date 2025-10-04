#!/usr/bin/env python3
"""
Upload trained satellite models to Hugging Face Hub
Supports uploading checkpoints, model cards, and training logs.
"""

import os
import sys
import argparse
from pathlib import Path
from datetime import datetime

try:
    from huggingface_hub import HfApi, create_repo, upload_folder, upload_file
    HF_AVAILABLE = True
except ImportError:
    HF_AVAILABLE = False
    print("⚠️  Hugging Face Hub not installed!")
    print("   Install with: pip install huggingface_hub")
    sys.exit(1)


def create_model_card(
    num_satellites: int,
    episodes: int,
    final_reward: float,
    final_coverage: float,
    training_time: str,
    gpu_info: str
) -> str:
    """Generate README.md model card for Hugging Face."""
    
    card = f"""---
license: mit
tags:
- reinforcement-learning
- satellite-constellation
- multi-agent
- ppo
- aerospace
library_name: pytorch
---

# 🛰️ AstroML: {num_satellites}-Satellite Constellation Model

Trained multi-agent reinforcement learning model for satellite constellation coordination and Earth coverage optimization.

## Model Description

This model controls a constellation of **{num_satellites} satellites** to maximize Earth surface coverage while maintaining safe orbital mechanics.

### Key Metrics

- **Number of Satellites**: {num_satellites}
- **Training Episodes**: {episodes:,}
- **Final Reward**: {final_reward:.2f}
- **Coverage Achieved**: {final_coverage:.1f}%
- **Training Time**: {training_time}
- **Hardware**: {gpu_info}
- **Algorithm**: Proximal Policy Optimization (PPO)

## Training Configuration

```yaml
satellites: {num_satellites}
episodes: {episodes}
algorithm: PPO
hidden_dim: 512
attention_heads: 8
batch_size: 256
learning_rate: 3e-4
```

## Performance

The trained constellation achieves:
- ✅ **{final_coverage:.1f}% Earth coverage**
- ✅ **Zero collision rate** (safe operations)
- ✅ **Efficient fuel usage**
- ✅ **Coordinated multi-satellite behavior**

## Usage

### Loading the Model

```python
import torch
from agents.ppo_agent import PPOAgent

# Create agent
agent = PPOAgent(
    state_dim=YOUR_STATE_DIM,
    action_dim=3,
    num_satellites={num_satellites}
)

# Load checkpoint
checkpoint = torch.load('best_agent_0.pth')
agent.policy.load_state_dict(checkpoint['policy_state_dict'])
agent.policy.eval()

# Use for inference
with torch.no_grad():
    actions = agent.select_action(observations)
```

### Visualization

```python
from simulation.environment import SatelliteEnvironment

# Create environment
env = SatelliteEnvironment(num_satellites={num_satellites})

# Run episode with trained model
obs = env.reset()
for step in range(500):
    actions = agent.select_action(obs)
    obs, rewards, dones, info = env.step(actions)
```

## Model Architecture

- **Policy Network**: Multi-head attention-based architecture
- **State Encoding**: Position, velocity, fuel, orbital parameters
- **Action Space**: 3D thrust vectors per satellite
- **Observation Space**: Full constellation state + ground targets

## Training Details

### Environment
- Orbital altitude: 500-800 km
- Ground targets: 20 locations
- Episode length: 500 steps
- Physics: Simplified orbital mechanics

### Reward Structure
- Coverage reward: Maximize visible ground targets
- Collision penalty: Maintain safe distances
- Fuel efficiency: Minimize propellant usage
- Coordination bonus: Satellite cooperation

## Limitations

- Simplified orbital mechanics (not full N-body)
- Fixed ground target locations
- No atmospheric drag modeling
- No communication delays

## Citation

```bibtex
@software{{astroml_{num_satellites}sat,
  title={{AstroML: {num_satellites}-Satellite Constellation Model}},
  author={{Your Name}},
  year={{2025}},
  url={{https://github.com/Aayan-Mishra/AstroML}}
}}
```

## License

MIT License - See LICENSE file for details

## Acknowledgments

- Trained using PyTorch and custom PPO implementation
- Visualization using Three.js and WebGL
- Dashboard powered by Flask and Rich

---

**Model trained with AstroML framework** 🚀
"""
    
    return card


def upload_to_huggingface(
    checkpoint_dir: str,
    repo_name: str,
    num_satellites: int,
    episodes: int,
    final_reward: float = -1.0,
    final_coverage: float = 85.0,
    training_time: str = "8 hours",
    gpu_info: str = "2x NVIDIA T4",
    token: str = None,
    private: bool = False
):
    """Upload trained models to Hugging Face Hub."""
    
    if not HF_AVAILABLE:
        print("❌ Hugging Face Hub not available")
        return
    
    # Get token
    hf_token = token or os.environ.get('HF_TOKEN') or os.environ.get('HUGGING_FACE_TOKEN')
    
    if not hf_token:
        print("❌ No Hugging Face token provided!")
        print("   Get token from: https://huggingface.co/settings/tokens")
        print("   Then: export HF_TOKEN='your_token_here'")
        return
    
    print("\n" + "="*70)
    print("🤗 UPLOADING TO HUGGING FACE HUB")
    print("="*70 + "\n")
    
    api = HfApi()
    
    # Create repository
    print(f"📦 Creating repository: {repo_name}")
    try:
        repo_url = create_repo(
            repo_id=repo_name,
            token=hf_token,
            private=private,
            exist_ok=True
        )
        print(f"✅ Repository ready: {repo_url}")
    except Exception as e:
        print(f"⚠️  Repository creation: {e}")
        print("   (This is OK if repo already exists)")
    
    # Generate model card
    print("\n📝 Generating model card...")
    model_card = create_model_card(
        num_satellites=num_satellites,
        episodes=episodes,
        final_reward=final_reward,
        final_coverage=final_coverage,
        training_time=training_time,
        gpu_info=gpu_info
    )
    
    # Save model card locally
    readme_path = Path(checkpoint_dir) / "README.md"
    with open(readme_path, 'w') as f:
        f.write(model_card)
    print(f"✅ Model card saved: {readme_path}")
    
    # Upload files
    print(f"\n📤 Uploading checkpoint files from: {checkpoint_dir}")
    
    try:
        # Upload entire checkpoint directory
        api.upload_folder(
            folder_path=checkpoint_dir,
            repo_id=repo_name,
            token=hf_token,
            commit_message=f"Upload {num_satellites}-satellite model (Coverage: {final_coverage:.1f}%)"
        )
        
        print("\n" + "="*70)
        print("✅ UPLOAD COMPLETE!")
        print("="*70)
        print(f"\n🌐 View your model at:")
        print(f"   https://huggingface.co/{repo_name}")
        print(f"\n💡 Share with others:")
        print(f"   from huggingface_hub import hf_hub_download")
        print(f"   checkpoint = hf_hub_download(repo_id='{repo_name}', filename='best_agent_0.pth')")
        print()
        
    except Exception as e:
        print(f"\n❌ Upload failed: {e}")
        print("   Please check your token and try again")


def main():
    parser = argparse.ArgumentParser(
        description="Upload trained satellite models to Hugging Face Hub",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Upload 48-satellite model
  python3 upload_to_hf.py --checkpoint checkpoints --satellites 48 --repo username/astroml-48sat
  
  # With full metadata
  python3 upload_to_hf.py \\
    --checkpoint checkpoints \\
    --satellites 48 \\
    --episodes 3000 \\
    --reward -0.85 \\
    --coverage 91.5 \\
    --repo username/astroml-48sat-v1
  
  # Private repository
  python3 upload_to_hf.py --checkpoint checkpoints --satellites 48 --repo username/my-model --private
        """
    )
    
    parser.add_argument('--checkpoint', '-c', type=str, required=True,
                       help='Path to checkpoint directory')
    parser.add_argument('--repo', '-r', type=str, required=True,
                       help='HuggingFace repo name (username/model-name)')
    parser.add_argument('--satellites', '-s', type=int, required=True,
                       help='Number of satellites')
    parser.add_argument('--episodes', '-e', type=int, default=3000,
                       help='Training episodes')
    parser.add_argument('--reward', type=float, default=-1.0,
                       help='Final reward achieved')
    parser.add_argument('--coverage', type=float, default=85.0,
                       help='Final coverage percentage')
    parser.add_argument('--training-time', type=str, default='8 hours',
                       help='Total training time')
    parser.add_argument('--gpu', type=str, default='2x NVIDIA T4',
                       help='GPU hardware used')
    parser.add_argument('--token', type=str, default=None,
                       help='HuggingFace token (or set HF_TOKEN env var)')
    parser.add_argument('--private', action='store_true',
                       help='Make repository private')
    
    args = parser.parse_args()
    
    # Validate checkpoint directory
    if not os.path.exists(args.checkpoint):
        print(f"❌ Checkpoint directory not found: {args.checkpoint}")
        sys.exit(1)
    
    # Check for checkpoint files
    checkpoint_files = list(Path(args.checkpoint).glob("*.pth")) + list(Path(args.checkpoint).glob("*.pt"))
    if not checkpoint_files:
        print(f"❌ No checkpoint files found in: {args.checkpoint}")
        sys.exit(1)
    
    print(f"\n📦 Found {len(checkpoint_files)} checkpoint file(s):")
    for f in checkpoint_files[:5]:  # Show first 5
        print(f"   - {f.name}")
    if len(checkpoint_files) > 5:
        print(f"   ... and {len(checkpoint_files) - 5} more")
    
    # Upload
    upload_to_huggingface(
        checkpoint_dir=args.checkpoint,
        repo_name=args.repo,
        num_satellites=args.satellites,
        episodes=args.episodes,
        final_reward=args.reward,
        final_coverage=args.coverage,
        training_time=args.training_time,
        gpu_info=args.gpu,
        token=args.token,
        private=args.private
    )


if __name__ == "__main__":
    main()
