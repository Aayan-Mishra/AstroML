"""
Beautiful Training Dashboard for AstroML
Provides both rich CLI interface and web dashboard for real-time monitoring.
"""

import time
import json
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
import numpy as np

try:
    from pyngrok import ngrok
    NGROK_AVAILABLE = True
except ImportError:
    NGROK_AVAILABLE = False
    ngrok = None

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeRemainingColumn
    from rich.layout import Layout
    from rich.live import Live
    from rich import box
    from rich.text import Text
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False
    print("⚠️  Install 'rich' for beautiful CLI: pip install rich")

try:
    from flask import Flask, render_template_string, jsonify
    from flask_cors import CORS
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False
    print("⚠️  Install 'flask' and 'flask-cors' for web dashboard: pip install flask flask-cors")


@dataclass
class TrainingMetrics:
    """Training metrics snapshot"""
    episode: int
    total_episodes: int
    episode_reward: float
    episode_length: int
    mean_reward: float
    std_reward: float
    mean_coverage: float
    max_coverage: float
    collisions: int
    safety_overrides: int
    elapsed_time: float
    episodes_per_sec: float
    best_reward: float


class BeautifulCLI:
    """Rich-based beautiful CLI interface"""
    
    def __init__(self, total_episodes: int, num_satellites: int, algorithm: str):
        if not RICH_AVAILABLE:
            self.enabled = False
            return
        
        self.enabled = True
        self.console = Console()
        self.total_episodes = total_episodes
        self.num_satellites = num_satellites
        self.algorithm = algorithm
        self.start_time = time.time()
        self.best_reward = -float('inf')
        
        # Print beautiful header
        self._print_header()
    
    def _print_header(self):
        """Print beautiful ASCII art header"""
        header = """
╔═══════════════════════════════════════════════════════════════════════╗
║                                                                       ║
║     █████╗ ███████╗████████╗██████╗  ██████╗ ███╗   ███╗██╗         ║
║    ██╔══██╗██╔════╝╚══██╔══╝██╔══██╗██╔═══██╗████╗ ████║██║         ║
║    ███████║███████╗   ██║   ██████╔╝██║   ██║██╔████╔██║██║         ║
║    ██╔══██║╚════██║   ██║   ██╔══██╗██║   ██║██║╚██╔╝██║██║         ║
║    ██║  ██║███████║   ██║   ██║  ██║╚██████╔╝██║ ╚═╝ ██║███████╗    ║
║    ╚═╝  ╚═╝╚══════╝   ╚═╝   ╚═╝  ╚═╝ ╚═════╝ ╚═╝     ╚═╝╚══════╝    ║
║                                                                       ║
║            Multi-Agent Satellite Constellation Training              ║
║                                                                       ║
╚═══════════════════════════════════════════════════════════════════════╝
"""
        self.console.print(header, style="bold cyan")
        
        # Configuration panel
        config_text = f"""
[bold cyan]Algorithm:[/] [yellow]{self.algorithm.upper()}[/]
[bold cyan]Satellites:[/] [yellow]{self.num_satellites}[/]
[bold cyan]Episodes:[/] [yellow]{self.total_episodes}[/]
[bold cyan]Started:[/] [yellow]{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}[/]
"""
        panel = Panel(config_text, title="🚀 Configuration", border_style="cyan", box=box.ROUNDED)
        self.console.print(panel)
        self.console.print()
    
    def update_episode(self, metrics: TrainingMetrics):
        """Update progress with episode metrics"""
        if not self.enabled:
            return
        
        # Update best reward
        if metrics.mean_reward > self.best_reward:
            self.best_reward = metrics.mean_reward
        
        # Progress percentage
        progress_pct = (metrics.episode / metrics.total_episodes) * 100
        
        # Create metrics table
        table = Table(show_header=True, header_style="bold cyan", box=box.ROUNDED)
        table.add_column("Metric", style="cyan", width=20)
        table.add_column("Value", style="yellow", width=20)
        table.add_column("Status", width=30)
        
        # Progress
        progress_bar = "█" * int(progress_pct / 2) + "░" * (50 - int(progress_pct / 2))
        table.add_row(
            "Progress",
            f"{metrics.episode}/{metrics.total_episodes}",
            f"[cyan]{progress_bar}[/] {progress_pct:.1f}%"
        )
        
        # Episode metrics
        table.add_row(
            "Episode Reward",
            f"{metrics.episode_reward:.2f}",
            self._get_trend_emoji(metrics.episode_reward, metrics.mean_reward)
        )
        
        table.add_row(
            "Episode Length",
            f"{metrics.episode_length}",
            "✓" if metrics.episode_length > 400 else "⚠"
        )
        
        # Mean metrics
        table.add_row(
            "Mean Reward (100ep)",
            f"{metrics.mean_reward:.2f}",
            f"Best: {self.best_reward:.2f} 🏆" if metrics.mean_reward >= self.best_reward else f"Best: {self.best_reward:.2f}"
        )
        
        table.add_row(
            "Std Reward",
            f"{metrics.std_reward:.3f}",
            "✓ Stable" if metrics.std_reward < 5.0 else "⚠ Unstable"
        )
        
        # Coverage metrics
        coverage_pct = metrics.mean_coverage * 100
        coverage_status = self._get_coverage_status(coverage_pct)
        table.add_row(
            "Coverage",
            f"{coverage_pct:.1f}%",
            coverage_status
        )
        
        table.add_row(
            "Max Coverage",
            f"{metrics.max_coverage * 100:.1f}%",
            "🎯"
        )
        
        # Safety metrics
        collision_status = "✅ Perfect!" if metrics.collisions == 0 else f"⚠️ {metrics.collisions} collisions"
        table.add_row(
            "Collisions",
            f"{metrics.collisions}",
            collision_status
        )
        
        table.add_row(
            "Safety Overrides",
            f"{metrics.safety_overrides}",
            "🛡️" if metrics.safety_overrides > 0 else "—"
        )
        
        # Performance
        table.add_row(
            "Speed",
            f"{metrics.episodes_per_sec:.2f} ep/s",
            "⚡"
        )
        
        eta_seconds = (metrics.total_episodes - metrics.episode) / metrics.episodes_per_sec if metrics.episodes_per_sec > 0 else 0
        eta_minutes = eta_seconds / 60
        table.add_row(
            "ETA",
            f"{eta_minutes:.1f} minutes",
            "⏱️"
        )
        
        # Print table
        self.console.clear()
        self._print_header()
        self.console.print(table)
        self.console.print()
    
    def _get_trend_emoji(self, current: float, mean: float) -> str:
        """Get trend emoji based on comparison"""
        if abs(current - mean) < 0.1:
            return "→ Steady"
        elif current > mean:
            return "↗️ Improving"
        else:
            return "↘️ Below average"
    
    def _get_coverage_status(self, coverage_pct: float) -> str:
        """Get coverage status with emoji"""
        if coverage_pct >= 70:
            return "🌟 Excellent!"
        elif coverage_pct >= 50:
            return "✨ Great!"
        elif coverage_pct >= 30:
            return "💫 Good"
        elif coverage_pct >= 10:
            return "🌙 Learning"
        else:
            return "🌑 Exploring"
    
    def print_evaluation(self, metrics: TrainingMetrics):
        """Print detailed evaluation panel"""
        if not self.enabled:
            return
        
        eval_text = f"""
[bold green]Episode {metrics.episode} Evaluation[/]

[cyan]Performance:[/]
  • Mean Reward: [yellow]{metrics.mean_reward:.2f}[/] ± {metrics.std_reward:.2f}
  • Mean Coverage: [yellow]{metrics.mean_coverage * 100:.1f}%[/]
  • Max Coverage: [yellow]{metrics.max_coverage * 100:.1f}%[/]

[cyan]Safety:[/]
  • Collisions: [yellow]{metrics.collisions}[/]
  • Safety Overrides: [yellow]{metrics.safety_overrides}[/]

[cyan]Training:[/]
  • Episodes Completed: [yellow]{metrics.episode}[/] / {metrics.total_episodes}
  • Speed: [yellow]{metrics.episodes_per_sec:.2f}[/] ep/s
"""
        panel = Panel(eval_text, title="📊 Evaluation Results", border_style="green", box=box.DOUBLE)
        self.console.print(panel)
        self.console.print()
    
    def print_checkpoint(self, episode: int, path: str):
        """Print checkpoint saved message"""
        if not self.enabled:
            return
        
        text = f"💾 Checkpoint saved at episode {episode}\n   → {path}"
        self.console.print(Panel(text, title="Checkpoint", border_style="blue", box=box.ROUNDED))
        self.console.print()
    
    def print_completion(self, metrics: TrainingMetrics):
        """Print training completion message"""
        if not self.enabled:
            return
        
        completion_text = f"""
[bold green]Training Complete! 🎉[/]

[cyan]Final Results:[/]
  • Total Episodes: [yellow]{metrics.episode}[/]
  • Best Reward: [yellow]{self.best_reward:.2f}[/]
  • Final Coverage: [yellow]{metrics.mean_coverage * 100:.1f}%[/]
  • Total Time: [yellow]{metrics.elapsed_time / 60:.1f}[/] minutes
  • Average Speed: [yellow]{metrics.episodes_per_sec:.2f}[/] ep/s

[cyan]Achievements:[/]
  {'✅ Zero Collisions!' if metrics.collisions == 0 else f'⚠️  {metrics.collisions} Collisions'}
  {'🌟 Excellent Coverage!' if metrics.mean_coverage >= 0.7 else ''}
  {'🏆 Stable Training!' if metrics.std_reward < 5.0 else ''}
"""
        panel = Panel(completion_text, title="🎊 Training Complete", border_style="green", box=box.DOUBLE)
        self.console.print(panel)


class WebDashboard:
    """Flask-based web dashboard for real-time monitoring"""
    
    def __init__(self, port: int = 8000):
        if not FLASK_AVAILABLE:
            self.enabled = False
            return
        
        self.enabled = True
        self.port = port
        self.app = Flask(__name__)
        CORS(self.app)
        
        self.metrics_history: List[Dict] = []
        self.current_metrics: Optional[TrainingMetrics] = None
        
        self._setup_routes()
        
        # Start server in background thread
        self.server_thread = threading.Thread(target=self._run_server, daemon=True)
        self.server_thread.start()
        
        print(f"🌐 Web Dashboard: http://localhost:{port}")
        print()
    
    def _setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/')
        def index():
            return render_template_string(self._get_html_template())
        
        @self.app.route('/api/metrics')
        def get_metrics():
            if self.current_metrics:
                return jsonify(asdict(self.current_metrics))
            return jsonify({})
        
        @self.app.route('/api/history')
        def get_history():
            return jsonify(self.metrics_history)
    
    def _run_server(self):
        """Run Flask server"""
        self.app.run(host='0.0.0.0', port=self.port, debug=False, use_reloader=False)
    
    def update(self, metrics: TrainingMetrics):
        """Update dashboard with new metrics"""
        if not self.enabled:
            return
        
        self.current_metrics = metrics
        self.metrics_history.append(asdict(metrics))
        
        # Keep only last 1000 episodes
        if len(self.metrics_history) > 1000:
            self.metrics_history = self.metrics_history[-1000:]
    
    def _get_html_template(self) -> str:
        """Get HTML template for dashboard"""
        return """
<!DOCTYPE html>
<html>
<head>
    <title>AstroML Training Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: linear-gradient(135deg, #0a0e27 0%, #1a1f3a 100%);
            color: #e0e0e0;
            padding: 20px;
        }
        .header {
            text-align: center;
            padding: 30px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 15px;
            margin-bottom: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
        }
        .header h1 {
            font-size: 3em;
            color: white;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        .header p {
            font-size: 1.2em;
            color: rgba(255,255,255,0.9);
            margin-top: 10px;
        }
        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .metric-card {
            background: rgba(255,255,255,0.05);
            backdrop-filter: blur(10px);
            border-radius: 15px;
            padding: 25px;
            border: 1px solid rgba(255,255,255,0.1);
            box-shadow: 0 8px 20px rgba(0,0,0,0.2);
            transition: transform 0.3s;
        }
        .metric-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 12px 30px rgba(0,0,0,0.3);
        }
        .metric-label {
            font-size: 0.9em;
            color: #9ca3af;
            margin-bottom: 8px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        .metric-value {
            font-size: 2.5em;
            font-weight: bold;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        .metric-subtext {
            font-size: 0.85em;
            color: #6b7280;
            margin-top: 8px;
        }
        .chart-container {
            background: rgba(255,255,255,0.05);
            backdrop-filter: blur(10px);
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 20px;
            border: 1px solid rgba(255,255,255,0.1);
            box-shadow: 0 8px 20px rgba(0,0,0,0.2);
        }
        .chart-title {
            font-size: 1.5em;
            margin-bottom: 20px;
            color: #e0e0e0;
        }
        .status-badge {
            display: inline-block;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: bold;
            margin-top: 10px;
        }
        .status-excellent { background: #10b981; color: white; }
        .status-good { background: #3b82f6; color: white; }
        .status-learning { background: #f59e0b; color: white; }
        .status-safe { background: #10b981; color: white; }
        .status-warning { background: #ef4444; color: white; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🛰️ AstroML Training</h1>
        <p>Real-time Multi-Agent Satellite Constellation Training</p>
    </div>

    <div class="metrics-grid">
        <div class="metric-card">
            <div class="metric-label">Episode</div>
            <div class="metric-value" id="episode">0</div>
            <div class="metric-subtext" id="progress">0%</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Mean Reward</div>
            <div class="metric-value" id="reward">0.00</div>
            <div class="metric-subtext" id="reward-trend">Initializing...</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">Coverage</div>
            <div class="metric-value" id="coverage">0%</div>
            <span class="status-badge status-learning" id="coverage-status">Learning</span>
        </div>
        <div class="metric-card">
            <div class="metric-label">Collisions</div>
            <div class="metric-value" id="collisions">0</div>
            <span class="status-badge status-safe" id="collision-status">Safe</span>
        </div>
        <div class="metric-card">
            <div class="metric-label">Speed</div>
            <div class="metric-value" id="speed">0.00</div>
            <div class="metric-subtext">episodes/sec</div>
        </div>
        <div class="metric-card">
            <div class="metric-label">ETA</div>
            <div class="metric-value" id="eta">--</div>
            <div class="metric-subtext">minutes remaining</div>
        </div>
    </div>

    <div class="chart-container">
        <div class="chart-title">📈 Reward Progress</div>
        <canvas id="rewardChart"></canvas>
    </div>

    <div class="chart-container">
        <div class="chart-title">🎯 Coverage Progress</div>
        <canvas id="coverageChart"></canvas>
    </div>

    <script>
        // Initialize charts
        const rewardCtx = document.getElementById('rewardChart').getContext('2d');
        const coverageCtx = document.getElementById('coverageChart').getContext('2d');

        const chartOptions = {
            responsive: true,
            maintainAspectRatio: true,
            aspectRatio: 3,
            plugins: {
                legend: { display: false }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255,255,255,0.1)' },
                    ticks: { color: '#9ca3af' }
                },
                y: {
                    grid: { color: 'rgba(255,255,255,0.1)' },
                    ticks: { color: '#9ca3af' }
                }
            }
        };

        const rewardChart = new Chart(rewardCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: 'Mean Reward',
                    data: [],
                    borderColor: 'rgb(102, 126, 234)',
                    backgroundColor: 'rgba(102, 126, 234, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: chartOptions
        });

        const coverageChart = new Chart(coverageCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: 'Coverage %',
                    data: [],
                    borderColor: 'rgb(16, 185, 129)',
                    backgroundColor: 'rgba(16, 185, 129, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: chartOptions
        });

        // Update metrics
        async function updateMetrics() {
            try {
                const response = await fetch('/api/metrics');
                const data = await response.json();
                
                if (data.episode) {
                    document.getElementById('episode').textContent = data.episode;
                    document.getElementById('progress').textContent = 
                        `${(data.episode / data.total_episodes * 100).toFixed(1)}% complete`;
                    
                    document.getElementById('reward').textContent = data.mean_reward.toFixed(2);
                    document.getElementById('reward-trend').textContent = 
                        `Std: ${data.std_reward.toFixed(3)}`;
                    
                    const coveragePct = (data.mean_coverage * 100).toFixed(1);
                    document.getElementById('coverage').textContent = coveragePct + '%';
                    
                    const coverageStatus = document.getElementById('coverage-status');
                    if (coveragePct >= 70) {
                        coverageStatus.textContent = 'Excellent!';
                        coverageStatus.className = 'status-badge status-excellent';
                    } else if (coveragePct >= 30) {
                        coverageStatus.textContent = 'Good';
                        coverageStatus.className = 'status-badge status-good';
                    } else {
                        coverageStatus.textContent = 'Learning';
                        coverageStatus.className = 'status-badge status-learning';
                    }
                    
                    document.getElementById('collisions').textContent = data.collisions;
                    const collisionStatus = document.getElementById('collision-status');
                    if (data.collisions === 0) {
                        collisionStatus.textContent = 'Safe ✅';
                        collisionStatus.className = 'status-badge status-safe';
                    } else {
                        collisionStatus.textContent = 'Warning!';
                        collisionStatus.className = 'status-badge status-warning';
                    }
                    
                    document.getElementById('speed').textContent = data.episodes_per_sec.toFixed(2);
                    
                    const etaMinutes = ((data.total_episodes - data.episode) / data.episodes_per_sec / 60);
                    document.getElementById('eta').textContent = etaMinutes.toFixed(0);
                    
                    // Update charts
                    const historyResponse = await fetch('/api/history');
                    const history = await historyResponse.json();
                    
                    if (history.length > 0) {
                        const episodes = history.map(h => h.episode);
                        const rewards = history.map(h => h.mean_reward);
                        const coverage = history.map(h => h.mean_coverage * 100);
                        
                        rewardChart.data.labels = episodes;
                        rewardChart.data.datasets[0].data = rewards;
                        rewardChart.update('none');
                        
                        coverageChart.data.labels = episodes;
                        coverageChart.data.datasets[0].data = coverage;
                        coverageChart.update('none');
                    }
                }
            } catch (e) {
                console.error('Error updating metrics:', e);
            }
        }

        // Update every 2 seconds
        setInterval(updateMetrics, 2000);
        updateMetrics();
    </script>
</body>
</html>
"""


class TrainingDashboard:
    """Combined CLI and Web dashboard"""
    
    def __init__(self, total_episodes: int, num_satellites: int, algorithm: str, web_port: int = 8000):
        self.cli = BeautifulCLI(total_episodes, num_satellites, algorithm)
        self.web = WebDashboard(web_port)
        self.start_time = time.time()
        self.episode_times = []
    
    def update(self, metrics: TrainingMetrics):
        """Update both CLI and web dashboard"""
        # Update metrics with timing info
        metrics.elapsed_time = time.time() - self.start_time
        
        self.episode_times.append(time.time())
        if len(self.episode_times) > 100:
            self.episode_times = self.episode_times[-100:]
        
        if len(self.episode_times) >= 2:
            time_per_episode = (self.episode_times[-1] - self.episode_times[0]) / (len(self.episode_times) - 1)
            metrics.episodes_per_sec = 1.0 / time_per_episode if time_per_episode > 0 else 0
        
        # Update dashboards
        self.cli.update_episode(metrics)
        self.web.update(metrics)
    
    def print_evaluation(self, metrics: TrainingMetrics):
        """Print evaluation results"""
        self.cli.print_evaluation(metrics)
    
    def print_checkpoint(self, episode: int, path: str):
        """Print checkpoint saved"""
        self.cli.print_checkpoint(episode, path)
    
    def print_completion(self, metrics: TrainingMetrics):
        """Print training completion"""
        self.cli.print_completion(metrics)
