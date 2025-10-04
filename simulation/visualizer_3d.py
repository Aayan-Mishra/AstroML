"""
3D Visualization for Satellite Constellation (Optional Demo Layer)
Portfolio demonstration of satellite network in 3D space.
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.animation import FuncAnimation
from typing import Dict, List, Optional
import matplotlib.patches as mpatches

from agents.satellite_agent import SatelliteState
from utils.physics import OrbitalMechanics


class Visualizer3D:
    """
    3D visualization of satellite constellation.
    Optional demo layer for portfolio presentation.
    """
    
    def __init__(
        self,
        earth_radius: float = 6_371_000.0,
        figsize: tuple = (12, 10)
    ):
        """
        Initialize 3D visualizer.
        
        Args:
            earth_radius: Earth radius in meters
            figsize: Figure size
        """
        self.earth_radius = earth_radius
        self.fig = plt.figure(figsize=figsize)
        self.ax = self.fig.add_subplot(111, projection='3d')
        
        # Plot elements
        self.satellite_plots = {}
        self.trajectory_plots = {}
        self.comm_link_plots = []
        
        # Data storage
        self.trajectory_history: Dict[int, List[np.ndarray]] = {}
        self.max_history = 100
        
        self._setup_plot()
    
    def _setup_plot(self):
        """Setup 3D plot with Earth."""
        # Draw Earth
        u = np.linspace(0, 2 * np.pi, 50)
        v = np.linspace(0, np.pi, 50)
        x = self.earth_radius * np.outer(np.cos(u), np.sin(v))
        y = self.earth_radius * np.outer(np.sin(u), np.sin(v))
        z = self.earth_radius * np.outer(np.ones(np.size(u)), np.cos(v))
        
        self.ax.plot_surface(x, y, z, color='blue', alpha=0.3, linewidth=0)
        
        # Set labels and limits
        self.ax.set_xlabel('X (m)', fontsize=10)
        self.ax.set_ylabel('Y (m)', fontsize=10)
        self.ax.set_zlabel('Z (m)', fontsize=10)
        
        lim = 2_000_000
        self.ax.set_xlim([-lim, lim])
        self.ax.set_ylim([-lim, lim])
        self.ax.set_zlim([-lim, lim])
        
        self.ax.set_title('AstroML: Satellite Constellation', fontsize=14, fontweight='bold')
        
        # Create legend
        satellite_patch = mpatches.Patch(color='red', label='Satellites')
        trajectory_patch = mpatches.Patch(color='gray', label='Trajectories')
        comm_patch = mpatches.Patch(color='green', label='Communication Links')
        earth_patch = mpatches.Patch(color='blue', label='Earth', alpha=0.3)
        
        self.ax.legend(
            handles=[satellite_patch, trajectory_patch, comm_patch, earth_patch],
            loc='upper right'
        )
    
    def update(
        self,
        satellite_states: Dict[int, SatelliteState],
        show_trajectories: bool = True,
        show_comm_links: bool = True
    ):
        """
        Update visualization with current satellite states.
        
        Args:
            satellite_states: Current states of all satellites
            show_trajectories: Whether to show trajectory history
            show_comm_links: Whether to show communication links
        """
        # Clear previous communication links
        for link in self.comm_link_plots:
            link.remove()
        self.comm_link_plots.clear()
        
        # Update satellites
        for sat_id, state in satellite_states.items():
            pos = state.position
            
            # Store trajectory
            if sat_id not in self.trajectory_history:
                self.trajectory_history[sat_id] = []
            self.trajectory_history[sat_id].append(pos.copy())
            
            # Limit trajectory history
            if len(self.trajectory_history[sat_id]) > self.max_history:
                self.trajectory_history[sat_id].pop(0)
            
            # Plot satellite
            if sat_id in self.satellite_plots:
                self.satellite_plots[sat_id].remove()
            
            self.satellite_plots[sat_id] = self.ax.scatter(
                [pos[0]], [pos[1]], [pos[2]],
                c='red', s=100, marker='o', edgecolors='black', linewidths=1.5
            )
            
            # Plot trajectory
            if show_trajectories and len(self.trajectory_history[sat_id]) > 1:
                if sat_id in self.trajectory_plots:
                    self.trajectory_plots[sat_id].remove()
                
                traj = np.array(self.trajectory_history[sat_id])
                self.trajectory_plots[sat_id] = self.ax.plot(
                    traj[:, 0], traj[:, 1], traj[:, 2],
                    'gray', alpha=0.5, linewidth=1
                )[0]
        
        # Draw communication links
        if show_comm_links:
            sat_ids = list(satellite_states.keys())
            for i, sat_id_1 in enumerate(sat_ids):
                for sat_id_2 in sat_ids[i+1:]:
                    pos_1 = satellite_states[sat_id_1].position
                    pos_2 = satellite_states[sat_id_2].position
                    
                    # Check if within communication range
                    distance = np.linalg.norm(pos_1 - pos_2)
                    if distance < 5_000_000:  # 5000 km
                        link = self.ax.plot(
                            [pos_1[0], pos_2[0]],
                            [pos_1[1], pos_2[1]],
                            [pos_1[2], pos_2[2]],
                            'g--', alpha=0.3, linewidth=0.5
                        )[0]
                        self.comm_link_plots.append(link)
        
        plt.draw()
        plt.pause(0.01)
    
    def add_info_text(self, text: str, position: tuple = (0.02, 0.95)):
        """Add information text to the plot."""
        self.ax.text2D(
            position[0], position[1], text,
            transform=self.ax.transAxes,
            fontsize=10,
            verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5)
        )
    
    def save_frame(self, filename: str):
        """Save current frame as image."""
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        print(f"Frame saved to {filename}")
    
    def show(self):
        """Display the plot."""
        plt.show()


def create_simple_animation(
    satellite_states_history: List[Dict[int, SatelliteState]],
    output_file: str = 'satellite_animation.gif',
    fps: int = 10
):
    """
    Create animated GIF of satellite motion.
    
    Args:
        satellite_states_history: List of state dictionaries over time
        output_file: Output filename
        fps: Frames per second
    """
    viz = Visualizer3D()
    
    def update_frame(frame_idx):
        states = satellite_states_history[frame_idx]
        viz.update(states, show_trajectories=True, show_comm_links=True)
        viz.add_info_text(f"Time Step: {frame_idx}")
        return viz.ax,
    
    anim = FuncAnimation(
        viz.fig,
        update_frame,
        frames=len(satellite_states_history),
        interval=1000//fps,
        blit=False
    )
    
    anim.save(output_file, writer='pillow', fps=fps)
    print(f"Animation saved to {output_file}")
