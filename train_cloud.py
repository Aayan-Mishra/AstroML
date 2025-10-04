#!/usr/bin/env python3
"""
Train with Ngrok Support - Cloud Training Helper
Automatically enables ngrok tunnel for remote dashboard access.
"""

import os
import sys
import argparse

# Check for ngrok
try:
    from pyngrok import ngrok
    NGROK_AVAILABLE = True
except ImportError:
    NGROK_AVAILABLE = False
    print("⚠️  Ngrok not installed. Install with: pip install pyngrok")

def main():
    parser = argparse.ArgumentParser(description="Train with automatic ngrok tunnel")
    
    # Training arguments
    parser.add_argument('--satellites', type=int, default=48, help='Number of satellites')
    parser.add_argument('--episodes', type=int, default=3000, help='Training episodes')
    parser.add_argument('--hidden-dim', type=int, default=512, help='Hidden dimension')
    parser.add_argument('--num-heads', type=int, default=8, help='Attention heads')
    parser.add_argument('--batch-size', type=int, default=256, help='Batch size')
    parser.add_argument('--algorithm', type=str, default='ppo', help='Algorithm')
    parser.add_argument('--lr', type=float, default=3e-4, help='Learning rate')
    parser.add_argument('--save-interval', type=int, default=500, help='Save interval')
    parser.add_argument('--checkpoint-dir', type=str, default='checkpoints', help='Checkpoint dir')
    
    # Ngrok arguments
    parser.add_argument('--ngrok-token', type=str, default=None, help='Ngrok auth token')
    parser.add_argument('--dashboard-port', type=int, default=8000, help='Dashboard port')
    parser.add_argument('--viz-port', type=int, default=8001, help='Visualization port')
    
    args = parser.parse_args()
    
    # Setup ngrok
    ngrok_urls = {}
    if NGROK_AVAILABLE:
        # Get token from arg or environment
        token = args.ngrok_token or os.environ.get('NGROK_AUTH_TOKEN')
        
        if token:
            try:
                ngrok.set_auth_token(token)
                
                # Create tunnels
                print("\n" + "="*70)
                print("🌐 SETTING UP NGROK TUNNELS")
                print("="*70)
                
                # Dashboard tunnel
                dashboard_url = ngrok.connect(args.dashboard_port, bind_tls=True)
                ngrok_urls['dashboard'] = dashboard_url
                print(f"\n📊 Dashboard: {dashboard_url}")
                
                # Visualization tunnel (optional)
                try:
                    viz_url = ngrok.connect(args.viz_port, bind_tls=True)
                    ngrok_urls['visualization'] = viz_url
                    print(f"🎨 Visualization: {viz_url}")
                except:
                    print("⚠️  Visualization tunnel skipped (optional)")
                
                print(f"\n🔒 Secure HTTPS access from anywhere!")
                print("💡 Share these URLs to view training remotely")
                print("="*70 + "\n")
                
                # Save URLs to file
                with open('ngrok_urls.txt', 'w') as f:
                    for name, url in ngrok_urls.items():
                        f.write(f"{name}: {url}\n")
                print("📝 URLs saved to: ngrok_urls.txt\n")
                
            except Exception as e:
                print(f"⚠️  Ngrok setup failed: {e}")
                print("   Training will continue with local-only access\n")
        else:
            print("\n⚠️  No ngrok token provided!")
            print("   Set NGROK_AUTH_TOKEN environment variable or use --ngrok-token")
            print("   Get token from: https://dashboard.ngrok.com/get-started/your-authtoken\n")
    
    # Build train command
    train_cmd = [
        sys.executable, 'train.py',
        '--algorithm', args.algorithm,
        '--satellites', str(args.satellites),
        '--episodes', str(args.episodes),
        '--hidden-dim', str(args.hidden_dim),
        '--num-heads', str(args.num_heads),
        '--batch-size', str(args.batch_size),
        '--lr', str(args.lr),
        '--save-interval', str(args.save_interval),
        '--checkpoint-dir', args.checkpoint_dir
    ]
    
    print("🚀 Starting training...")
    print(f"   Command: {' '.join(train_cmd)}\n")
    
    # Run training
    import subprocess
    try:
        subprocess.run(train_cmd)
    except KeyboardInterrupt:
        print("\n\n⏸️  Training interrupted by user")
        if NGROK_AVAILABLE and ngrok_urls:
            print("🔌 Closing ngrok tunnels...")
            ngrok.kill()
        sys.exit(0)
    
    # Cleanup
    if NGROK_AVAILABLE and ngrok_urls:
        print("\n\n✅ Training complete!")
        print("🔌 Ngrok tunnels will close in 10 seconds...")
        import time
        time.sleep(10)
        ngrok.kill()


if __name__ == "__main__":
    main()
