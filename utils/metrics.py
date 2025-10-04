"""
Performance Metrics Module
Comprehensive metrics for evaluating satellite system performance.
"""

import numpy as np
from typing import Dict, List, Any
from dataclasses import dataclass


@dataclass
class SystemMetrics:
    """Container for system-wide performance metrics."""
    
    # Coverage Metrics
    total_coverage_area: float = 0.0
    avg_coverage_per_satellite: float = 0.0
    coverage_efficiency: float = 0.0  # actual / theoretical max
    
    # Fuel Metrics
    total_fuel_consumed: float = 0.0
    avg_fuel_efficiency: float = 0.0  # coverage per fuel unit
    fuel_remaining_percentage: float = 0.0
    
    # Safety Metrics
    total_collision_warnings: int = 0
    total_collision_events: int = 0
    total_safety_overrides: int = 0
    avg_min_separation_distance: float = 0.0
    
    # Task Metrics
    total_tasks_completed: int = 0
    total_tasks_failed: int = 0
    avg_task_duration: float = 0.0
    task_success_rate: float = 0.0
    
    # Network Metrics
    avg_network_connectivity: float = 0.0
    communication_uptime: float = 0.0
    avg_links_per_satellite: float = 0.0
    
    # Learning Metrics
    avg_reward: float = 0.0
    policy_convergence: float = 0.0
    exploration_rate: float = 0.0


class MetricsCalculator:
    """
    Calculate comprehensive performance metrics.
    """
    
    def __init__(self):
        """Initialize metrics calculator."""
        self.history: List[SystemMetrics] = []
    
    def compute_coverage_metrics(
        self,
        satellite_positions: List[np.ndarray],
        ground_targets: List[np.ndarray],
        coverage_radius: float = 1e6
    ) -> Dict[str, float]:
        """
        Compute coverage-related metrics.
        
        Args:
            satellite_positions: List of satellite positions
            ground_targets: List of ground target positions
            coverage_radius: Maximum coverage radius
            
        Returns:
            Dictionary of coverage metrics
        """
        # Count covered targets
        covered_targets = set()
        
        for target_idx, target in enumerate(ground_targets):
            for sat_pos in satellite_positions:
                # Simple distance-based coverage check
                distance = np.linalg.norm(sat_pos - target)
                if distance < coverage_radius:
                    covered_targets.add(target_idx)
                    break
        
        coverage_percentage = len(covered_targets) / len(ground_targets) if ground_targets else 0.0
        
        return {
            'covered_targets': len(covered_targets),
            'total_targets': len(ground_targets),
            'coverage_percentage': coverage_percentage,
            'avg_coverage_per_satellite': len(covered_targets) / len(satellite_positions)
        }
    
    def compute_fuel_metrics(
        self,
        fuel_levels: List[float],
        initial_fuel: float,
        coverage_achieved: float
    ) -> Dict[str, float]:
        """
        Compute fuel efficiency metrics.
        
        Args:
            fuel_levels: Current fuel levels
            initial_fuel: Initial fuel per satellite
            coverage_achieved: Coverage achieved
            
        Returns:
            Dictionary of fuel metrics
        """
        total_fuel_consumed = sum(initial_fuel - f for f in fuel_levels)
        avg_fuel_remaining = np.mean(fuel_levels)
        
        # Fuel efficiency: coverage per unit fuel consumed
        fuel_efficiency = coverage_achieved / (total_fuel_consumed + 1e-6)
        
        return {
            'total_fuel_consumed': total_fuel_consumed,
            'avg_fuel_remaining': avg_fuel_remaining,
            'fuel_remaining_percentage': avg_fuel_remaining / initial_fuel,
            'fuel_efficiency': fuel_efficiency,
            'min_fuel': min(fuel_levels),
            'max_fuel': max(fuel_levels)
        }
    
    def compute_safety_metrics(
        self,
        satellite_positions: List[np.ndarray],
        collision_events: int,
        collision_warnings: int,
        safety_overrides: int
    ) -> Dict[str, float]:
        """
        Compute safety-related metrics.
        
        Args:
            satellite_positions: List of satellite positions
            collision_events: Number of collision events
            collision_warnings: Number of collision warnings
            safety_overrides: Number of safety overrides
            
        Returns:
            Dictionary of safety metrics
        """
        # Compute all pairwise distances
        distances = []
        for i, pos1 in enumerate(satellite_positions):
            for pos2 in satellite_positions[i+1:]:
                distances.append(np.linalg.norm(pos1 - pos2))
        
        min_separation = min(distances) if distances else float('inf')
        avg_separation = np.mean(distances) if distances else float('inf')
        
        return {
            'collision_events': collision_events,
            'collision_warnings': collision_warnings,
            'safety_overrides': safety_overrides,
            'min_separation_distance': min_separation,
            'avg_separation_distance': avg_separation,
            'safety_score': 1.0 - (collision_events / (len(satellite_positions) * 1000))
        }
    
    def compute_network_metrics(
        self,
        satellite_positions: List[np.ndarray],
        comm_range: float = 5e6
    ) -> Dict[str, float]:
        """
        Compute network connectivity metrics.
        
        Args:
            satellite_positions: List of satellite positions
            comm_range: Communication range
            
        Returns:
            Dictionary of network metrics
        """
        n_satellites = len(satellite_positions)
        
        # Build adjacency matrix
        adjacency = np.zeros((n_satellites, n_satellites))
        
        for i, pos1 in enumerate(satellite_positions):
            for j, pos2 in enumerate(satellite_positions):
                if i != j:
                    distance = np.linalg.norm(pos1 - pos2)
                    if distance < comm_range:
                        adjacency[i, j] = 1
        
        # Compute metrics
        total_links = np.sum(adjacency) / 2  # Undirected graph
        avg_links_per_satellite = total_links / n_satellites
        
        # Network connectivity (simplified: at least one link per satellite)
        satellites_with_links = np.sum(np.sum(adjacency, axis=1) > 0)
        connectivity_percentage = satellites_with_links / n_satellites
        
        return {
            'total_links': total_links,
            'avg_links_per_satellite': avg_links_per_satellite,
            'connectivity_percentage': connectivity_percentage,
            'isolated_satellites': n_satellites - satellites_with_links
        }
    
    def compute_task_metrics(
        self,
        tasks_completed: int,
        tasks_failed: int,
        task_durations: List[float]
    ) -> Dict[str, float]:
        """
        Compute task performance metrics.
        
        Args:
            tasks_completed: Number of completed tasks
            tasks_failed: Number of failed tasks
            task_durations: List of task durations
            
        Returns:
            Dictionary of task metrics
        """
        total_tasks = tasks_completed + tasks_failed
        success_rate = tasks_completed / total_tasks if total_tasks > 0 else 0.0
        
        avg_duration = np.mean(task_durations) if task_durations else 0.0
        
        return {
            'tasks_completed': tasks_completed,
            'tasks_failed': tasks_failed,
            'total_tasks': total_tasks,
            'success_rate': success_rate,
            'avg_task_duration': avg_duration
        }
    
    def compute_system_metrics(
        self,
        satellite_positions: List[np.ndarray],
        fuel_levels: List[float],
        ground_targets: List[np.ndarray],
        collision_events: int = 0,
        collision_warnings: int = 0,
        safety_overrides: int = 0,
        tasks_completed: int = 0,
        tasks_failed: int = 0,
        initial_fuel: float = 100.0
    ) -> SystemMetrics:
        """
        Compute all system metrics.
        
        Returns:
            SystemMetrics object with all metrics
        """
        # Coverage metrics
        coverage = self.compute_coverage_metrics(
            satellite_positions, ground_targets
        )
        
        # Fuel metrics
        fuel = self.compute_fuel_metrics(
            fuel_levels, initial_fuel, coverage['coverage_percentage']
        )
        
        # Safety metrics
        safety = self.compute_safety_metrics(
            satellite_positions, collision_events, collision_warnings, safety_overrides
        )
        
        # Network metrics
        network = self.compute_network_metrics(satellite_positions)
        
        # Task metrics
        tasks = self.compute_task_metrics(tasks_completed, tasks_failed, [])
        
        # Create SystemMetrics
        metrics = SystemMetrics(
            total_coverage_area=coverage['coverage_percentage'],
            avg_coverage_per_satellite=coverage['avg_coverage_per_satellite'],
            coverage_efficiency=coverage['coverage_percentage'],
            
            total_fuel_consumed=fuel['total_fuel_consumed'],
            avg_fuel_efficiency=fuel['fuel_efficiency'],
            fuel_remaining_percentage=fuel['fuel_remaining_percentage'],
            
            total_collision_warnings=safety['collision_warnings'],
            total_collision_events=safety['collision_events'],
            total_safety_overrides=safety['safety_overrides'],
            avg_min_separation_distance=safety['min_separation_distance'],
            
            total_tasks_completed=tasks['tasks_completed'],
            total_tasks_failed=tasks['tasks_failed'],
            task_success_rate=tasks['success_rate'],
            
            avg_network_connectivity=network['connectivity_percentage'],
            avg_links_per_satellite=network['avg_links_per_satellite']
        )
        
        self.history.append(metrics)
        
        return metrics
    
    def get_summary_report(self) -> str:
        """
        Generate human-readable summary report.
        
        Returns:
            Formatted report string
        """
        if not self.history:
            return "No metrics history available."
        
        latest = self.history[-1]
        
        report = "\n" + "="*70 + "\n"
        report += "ASTROML SYSTEM PERFORMANCE REPORT\n"
        report += "="*70 + "\n\n"
        
        report += "COVERAGE METRICS:\n"
        report += f"  Coverage Efficiency:          {latest.coverage_efficiency*100:.2f}%\n"
        report += f"  Avg Coverage per Satellite:   {latest.avg_coverage_per_satellite:.2f}\n\n"
        
        report += "FUEL METRICS:\n"
        report += f"  Total Fuel Consumed:          {latest.total_fuel_consumed:.2f} kg\n"
        report += f"  Fuel Remaining:               {latest.fuel_remaining_percentage*100:.2f}%\n"
        report += f"  Fuel Efficiency:              {latest.avg_fuel_efficiency:.4f}\n\n"
        
        report += "SAFETY METRICS:\n"
        report += f"  Collision Events:             {latest.total_collision_events}\n"
        report += f"  Collision Warnings:           {latest.total_collision_warnings}\n"
        report += f"  Safety Overrides:             {latest.total_safety_overrides}\n"
        report += f"  Min Separation:               {latest.avg_min_separation_distance/1000:.2f} km\n\n"
        
        report += "TASK METRICS:\n"
        report += f"  Tasks Completed:              {latest.total_tasks_completed}\n"
        report += f"  Tasks Failed:                 {latest.total_tasks_failed}\n"
        report += f"  Success Rate:                 {latest.task_success_rate*100:.2f}%\n\n"
        
        report += "NETWORK METRICS:\n"
        report += f"  Network Connectivity:         {latest.avg_network_connectivity*100:.2f}%\n"
        report += f"  Avg Links per Satellite:      {latest.avg_links_per_satellite:.2f}\n"
        
        report += "\n" + "="*70 + "\n"
        
        return report
    
    def export_metrics_csv(self, filename: str = "system_metrics.csv"):
        """Export metrics history to CSV."""
        import csv
        from dataclasses import asdict
        
        if not self.history:
            print("No metrics to export.")
            return
        
        with open(filename, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=asdict(self.history[0]).keys())
            writer.writeheader()
            
            for metrics in self.history:
                writer.writerow(asdict(metrics))
        
        print(f"Metrics exported to {filename}")
