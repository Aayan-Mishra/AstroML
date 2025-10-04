"""
Professional 3D Rendering Engine for Satellite Visualization
Uses WebGL/Three.js for high-performance, interactive 3D graphics.
"""

import numpy as np
import json
import webbrowser
import os
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, asdict


def convert_to_json_serializable(obj):
    """Convert numpy types to Python native types for JSON serialization."""
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, (np.float32, np.float64)):
        return float(obj)
    elif isinstance(obj, (np.int32, np.int64)):
        return int(obj)
    elif isinstance(obj, dict):
        return {k: convert_to_json_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [convert_to_json_serializable(item) for item in obj]
    else:
        return obj


@dataclass
class Satellite3D:
    """3D satellite representation."""
    id: int
    position: List[float]
    velocity: List[float]
    color: str
    trajectory: List[List[float]]
    fuel: float
    active: bool = True


@dataclass
class GroundTarget3D:
    """3D ground target representation."""
    id: int
    position: List[float]
    latitude: float
    longitude: float
    covered: bool = False
    color: str = "#00ff00"


@dataclass
class CommunicationLink:
    """Communication link between satellites."""
    sat1_id: int
    sat2_id: int
    strength: float
    color: str = "#00ffff"


class WebGLRenderer:
    """
    High-performance 3D renderer using Three.js/WebGL.
    Generates interactive HTML visualization with smooth animations.
    """
    
    def __init__(
        self,
        earth_radius: float = 6_371_000.0,
        scale_factor: float = 1e-6,
        max_trajectory_points: int = 500
    ):
        """
        Initialize WebGL renderer.
        
        Args:
            earth_radius: Earth radius in meters
            scale_factor: Scale for visualization (default: km)
            max_trajectory_points: Maximum trajectory history
        """
        self.earth_radius = earth_radius * scale_factor
        self.scale_factor = scale_factor
        self.max_trajectory_points = max_trajectory_points
        
        self.satellites: Dict[int, Satellite3D] = {}
        self.ground_targets: List[GroundTarget3D] = []
        self.communication_links: List[CommunicationLink] = []
        
        self.frame_data = []  # Store animation frames
        self.current_frame = 0
        
    def add_satellite(
        self,
        sat_id: int,
        position: np.ndarray,
        velocity: np.ndarray,
        fuel: float,
        color: Optional[str] = None
    ):
        """Add or update satellite."""
        # Convert to native Python types for JSON serialization
        pos_scaled = [float(x) for x in (position * self.scale_factor)]
        vel_scaled = [float(x) for x in (velocity * self.scale_factor)]
        fuel_float = float(fuel)
        
        if sat_id not in self.satellites:
            # Generate color if not provided
            if color is None:
                hue = (sat_id * 137.5) % 360  # Golden angle for distinct colors
                color = f"hsl({hue}, 80%, 60%)"
            
            self.satellites[sat_id] = Satellite3D(
                id=int(sat_id),
                position=pos_scaled,
                velocity=vel_scaled,
                color=color,
                trajectory=[pos_scaled],
                fuel=fuel_float
            )
        else:
            sat = self.satellites[sat_id]
            sat.position = pos_scaled
            sat.velocity = vel_scaled
            sat.fuel = fuel_float
            sat.trajectory.append(pos_scaled)
            
            # Limit trajectory length
            if len(sat.trajectory) > self.max_trajectory_points:
                sat.trajectory = sat.trajectory[-self.max_trajectory_points:]
    
    def add_ground_target(
        self,
        target_id: int,
        position: np.ndarray,
        covered: bool = False
    ):
        """Add ground target."""
        # Convert to native Python types for JSON serialization
        pos_scaled = [float(x) for x in (position * self.scale_factor)]
        
        # Compute lat/lon
        x, y, z = position
        r = np.linalg.norm(position)
        lat = float(np.degrees(np.arcsin(z / r))) if r > 0 else 0.0
        lon = float(np.degrees(np.arctan2(y, x)))
        
        color = "#00ff00" if covered else "#ffaa00"
        
        self.ground_targets.append(GroundTarget3D(
            id=int(target_id),
            position=pos_scaled,
            latitude=lat,
            longitude=lon,
            covered=bool(covered),
            color=color
        ))
    
    def add_communication_link(
        self,
        sat1_id: int,
        sat2_id: int,
        strength: float = 1.0
    ):
        """Add communication link between satellites."""
        if sat1_id in self.satellites and sat2_id in self.satellites:
            self.communication_links.append(CommunicationLink(
                sat1_id=int(sat1_id),
                sat2_id=int(sat2_id),
                strength=float(strength),
                color=f"rgba(0, 255, 255, {float(strength) * 0.8})"
            ))
    
    def update_coverage(self, covered_target_ids: List[int]):
        """Update which targets are covered."""
        covered_set = set(covered_target_ids)
        for target in self.ground_targets:
            target.covered = target.id in covered_set
            target.color = "#00ff00" if target.covered else "#ffaa00"
    
    def capture_frame(self):
        """Capture current state as animation frame."""
        frame = {
            'frame_num': int(self.current_frame),
            'satellites': {
                int(sat_id): convert_to_json_serializable(asdict(sat))
                for sat_id, sat in self.satellites.items()
            },
            'ground_targets': [
                convert_to_json_serializable(asdict(t)) 
                for t in self.ground_targets
            ],
            'comm_links': [
                convert_to_json_serializable(asdict(link)) 
                for link in self.communication_links
            ]
        }
        self.frame_data.append(frame)
        self.current_frame += 1
        
        # Clear transient data
        self.communication_links = []
    
    def generate_html(self, output_path: str = "satellite_viz.html"):
        """
        Generate interactive HTML visualization.
        
        Args:
            output_path: Output HTML file path
        """
        html_content = self._build_html_template()
        
        # Write to file
        with open(output_path, 'w') as f:
            f.write(html_content)
        
        print(f"✓ Generated 3D visualization: {output_path}")
        return output_path
    
    def _build_html_template(self) -> str:
        """Build complete HTML with Three.js visualization."""
        
        # Serialize frame data
        frame_data_json = json.dumps(self.frame_data, indent=2)
        
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AstroML - Satellite Constellation 3D</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #0a0e27 0%, #1a1f3a 100%);
            color: #fff;
            overflow: hidden;
        }}
        
        #container {{
            width: 100vw;
            height: 100vh;
            position: relative;
        }}
        
        #canvas {{
            width: 100%;
            height: 100%;
            display: block;
        }}
        
        #controls {{
            position: absolute;
            top: 20px;
            left: 20px;
            background: rgba(10, 14, 39, 0.9);
            backdrop-filter: blur(10px);
            padding: 20px;
            border-radius: 15px;
            border: 1px solid rgba(255, 255, 255, 0.1);
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.5);
            z-index: 100;
            max-width: 300px;
        }}
        
        #controls h1 {{
            font-size: 24px;
            margin-bottom: 10px;
            background: linear-gradient(90deg, #00d4ff, #00ff88);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }}
        
        #controls h2 {{
            font-size: 16px;
            margin-top: 15px;
            margin-bottom: 8px;
            color: #00d4ff;
        }}
        
        .control-group {{
            margin: 10px 0;
        }}
        
        .control-group label {{
            display: block;
            font-size: 12px;
            margin-bottom: 5px;
            color: #aaa;
        }}
        
        button {{
            background: linear-gradient(135deg, #00d4ff, #0088ff);
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 14px;
            font-weight: 600;
            transition: all 0.3s;
            width: 100%;
            margin: 5px 0;
        }}
        
        button:hover {{
            transform: translateY(-2px);
            box-shadow: 0 5px 20px rgba(0, 212, 255, 0.4);
        }}
        
        button:active {{
            transform: translateY(0);
        }}
        
        input[type="range"] {{
            width: 100%;
            margin: 5px 0;
        }}
        
        #stats {{
            position: absolute;
            top: 20px;
            right: 20px;
            background: rgba(10, 14, 39, 0.9);
            backdrop-filter: blur(10px);
            padding: 15px;
            border-radius: 10px;
            border: 1px solid rgba(255, 255, 255, 0.1);
            font-size: 12px;
            z-index: 100;
            min-width: 200px;
        }}
        
        .stat-row {{
            display: flex;
            justify-content: space-between;
            margin: 5px 0;
            padding: 5px 0;
            border-bottom: 1px solid rgba(255, 255, 255, 0.05);
        }}
        
        .stat-label {{
            color: #aaa;
        }}
        
        .stat-value {{
            color: #00ff88;
            font-weight: 600;
        }}
        
        .checkbox-group {{
            display: flex;
            align-items: center;
            margin: 8px 0;
        }}
        
        .checkbox-group input {{
            margin-right: 8px;
        }}
        
        .checkbox-group label {{
            font-size: 13px;
            cursor: pointer;
        }}
        
        #timeline {{
            position: absolute;
            bottom: 20px;
            left: 50%;
            transform: translateX(-50%);
            width: 80%;
            max-width: 800px;
            background: rgba(10, 14, 39, 0.9);
            backdrop-filter: blur(10px);
            padding: 15px;
            border-radius: 10px;
            border: 1px solid rgba(255, 255, 255, 0.1);
            z-index: 100;
        }}
        
        #progressBar {{
            width: 100%;
            height: 6px;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 3px;
            overflow: hidden;
            margin: 10px 0;
        }}
        
        #progressFill {{
            height: 100%;
            background: linear-gradient(90deg, #00d4ff, #00ff88);
            width: 0%;
            transition: width 0.1s;
        }}
    </style>
</head>
<body>
    <div id="container">
        <canvas id="canvas"></canvas>
        
        <div id="controls">
            <h1>🛰️ AstroML</h1>
            <p style="font-size: 12px; color: #aaa; margin-bottom: 15px;">
                Interactive Satellite Visualization
            </p>
            
            <h2>Animation</h2>
            <button id="playPause">▶️ Play</button>
            <button id="reset">⏮️ Reset</button>
            
            <div class="control-group">
                <label>Speed: <span id="speedValue">1x</span></label>
                <input type="range" id="speed" min="0.1" max="5" step="0.1" value="1">
            </div>
            
            <h2>Display Options</h2>
            <div class="checkbox-group">
                <input type="checkbox" id="showTrajectories" checked>
                <label for="showTrajectories">Trajectories</label>
            </div>
            <div class="checkbox-group">
                <input type="checkbox" id="showTargets" checked>
                <label for="showTargets">Ground Targets</label>
            </div>
            <div class="checkbox-group">
                <input type="checkbox" id="showLinks" checked>
                <label for="showLinks">Comm Links</label>
            </div>
            <div class="checkbox-group">
                <input type="checkbox" id="showEarth" checked>
                <label for="showEarth">Earth</label>
            </div>
            
            <h2>Camera</h2>
            <button id="viewTop">Top View</button>
            <button id="viewSide">Side View</button>
            <button id="viewFree">Free Rotate</button>
        </div>
        
        <div id="stats">
            <h3 style="margin-bottom: 10px; color: #00d4ff;">Mission Stats</h3>
            <div class="stat-row">
                <span class="stat-label">Frame:</span>
                <span class="stat-value" id="frameNum">0</span>
            </div>
            <div class="stat-row">
                <span class="stat-label">Satellites:</span>
                <span class="stat-value" id="satCount">0</span>
            </div>
            <div class="stat-row">
                <span class="stat-label">Targets Covered:</span>
                <span class="stat-value" id="targetsCovered">0/0</span>
            </div>
            <div class="stat-row">
                <span class="stat-label">Comm Links:</span>
                <span class="stat-value" id="commLinks">0</span>
            </div>
            <div class="stat-row">
                <span class="stat-label">Coverage:</span>
                <span class="stat-value" id="coverage">0%</span>
            </div>
        </div>
        
        <div id="timeline">
            <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 5px;">
                <span>Episode Progress</span>
                <span id="frameInfo">Frame 0 / 0</span>
            </div>
            <div id="progressBar">
                <div id="progressFill"></div>
            </div>
        </div>
    </div>
    
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script>
        // Frame data from Python
        const frameData = {frame_data_json};
        
        // Scene setup
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0x000011);
        scene.fog = new THREE.Fog(0x000011, 50000, 100000);
        
        const camera = new THREE.PerspectiveCamera(
            60,
            window.innerWidth / window.innerHeight,
            1,
            200000
        );
        camera.position.set(0, 15000, 20000);
        camera.lookAt(0, 0, 0);
        
        const renderer = new THREE.WebGLRenderer({{
            canvas: document.getElementById('canvas'),
            antialias: true,
            alpha: true
        }});
        renderer.setSize(window.innerWidth, window.innerHeight);
        renderer.setPixelRatio(window.devicePixelRatio);
        
        // Lights
        const ambientLight = new THREE.AmbientLight(0xffffff, 0.6);
        scene.add(ambientLight);
        
        const sunLight = new THREE.DirectionalLight(0xffffff, 1.0);
        sunLight.position.set(50000, 30000, 50000);
        scene.add(sunLight);
        
        const backLight = new THREE.DirectionalLight(0x6666ff, 0.3);
        backLight.position.set(-50000, -30000, -50000);
        scene.add(backLight);
        
        // Earth
        const earthRadius = {self.earth_radius};
        const earthGeometry = new THREE.SphereGeometry(earthRadius, 64, 64);
        const earthMaterial = new THREE.MeshPhongMaterial({{
            color: 0x2233ff,
            emissive: 0x112244,
            specular: 0x333333,
            shininess: 10,
            transparent: true,
            opacity: 0.9
        }});
        const earth = new THREE.Mesh(earthGeometry, earthMaterial);
        scene.add(earth);
        
        // Earth atmosphere
        const atmosphereGeometry = new THREE.SphereGeometry(earthRadius * 1.05, 64, 64);
        const atmosphereMaterial = new THREE.MeshBasicMaterial({{
            color: 0x4488ff,
            transparent: true,
            opacity: 0.15,
            side: THREE.BackSide
        }});
        const atmosphere = new THREE.Mesh(atmosphereGeometry, atmosphereMaterial);
        scene.add(atmosphere);
        
        // Stars
        const starsGeometry = new THREE.BufferGeometry();
        const starPositions = [];
        for (let i = 0; i < 5000; i++) {{
            const theta = Math.random() * Math.PI * 2;
            const phi = Math.random() * Math.PI;
            const r = 100000 + Math.random() * 50000;
            starPositions.push(
                r * Math.sin(phi) * Math.cos(theta),
                r * Math.sin(phi) * Math.sin(theta),
                r * Math.cos(phi)
            );
        }}
        starsGeometry.setAttribute('position', new THREE.Float32BufferAttribute(starPositions, 3));
        const starsMaterial = new THREE.PointsMaterial({{ color: 0xffffff, size: 50 }});
        const stars = new THREE.Points(starsGeometry, starsMaterial);
        scene.add(stars);
        
        // Data structures
        const satellites = {{}};
        const trajectories = {{}};
        const groundTargets = [];
        const commLinks = [];
        
        // Animation state
        let currentFrame = 0;
        let isPlaying = false;
        let animationSpeed = 1.0;
        let showTrajectories = true;
        let showTargets = true;
        let showLinks = true;
        let showEarth = true;
        
        // Create satellite
        function createSatellite(satData) {{
            const geometry = new THREE.OctahedronGeometry(200, 0);
            const material = new THREE.MeshPhongMaterial({{
                color: new THREE.Color(satData.color),
                emissive: new THREE.Color(satData.color),
                emissiveIntensity: 0.5,
                shininess: 100
            }});
            const satellite = new THREE.Mesh(geometry, material);
            
            // Add glow
            const glowGeometry = new THREE.OctahedronGeometry(300, 0);
            const glowMaterial = new THREE.MeshBasicMaterial({{
                color: new THREE.Color(satData.color),
                transparent: true,
                opacity: 0.3
            }});
            const glow = new THREE.Mesh(glowGeometry, glowMaterial);
            satellite.add(glow);
            
            scene.add(satellite);
            satellites[satData.id] = satellite;
            
            // Create trajectory line
            const trajMaterial = new THREE.LineBasicMaterial({{
                color: new THREE.Color(satData.color),
                transparent: true,
                opacity: 0.6,
                linewidth: 2
            }});
            const trajGeometry = new THREE.BufferGeometry();
            const trajectory = new THREE.Line(trajGeometry, trajMaterial);
            scene.add(trajectory);
            trajectories[satData.id] = trajectory;
        }}
        
        // Update frame
        function updateFrame(frameIndex) {{
            if (frameIndex >= frameData.length) {{
                isPlaying = false;
                return;
            }}
            
            const frame = frameData[frameIndex];
            currentFrame = frameIndex;
            
            // Update satellites
            Object.entries(frame.satellites).forEach(([satId, satData]) => {{
                if (!satellites[satId]) {{
                    createSatellite(satData);
                }}
                
                const sat = satellites[satId];
                sat.position.set(...satData.position);
                
                // Update trajectory
                if (showTrajectories && satData.trajectory.length > 1) {{
                    const points = satData.trajectory.map(p => new THREE.Vector3(...p));
                    trajectories[satId].geometry.setFromPoints(points);
                    trajectories[satId].visible = true;
                }} else {{
                    trajectories[satId].visible = false;
                }}
            }});
            
            // Update ground targets
            groundTargets.forEach(t => scene.remove(t));
            groundTargets.length = 0;
            
            if (showTargets) {{
                frame.ground_targets.forEach(targetData => {{
                    const geometry = new THREE.SphereGeometry(150, 16, 16);
                    const material = new THREE.MeshBasicMaterial({{
                        color: new THREE.Color(targetData.color),
                        transparent: true,
                        opacity: 0.8
                    }});
                    const target = new THREE.Mesh(geometry, material);
                    target.position.set(...targetData.position);
                    scene.add(target);
                    groundTargets.push(target);
                }});
            }}
            
            // Update comm links
            commLinks.forEach(l => scene.remove(l));
            commLinks.length = 0;
            
            if (showLinks) {{
                frame.comm_links.forEach(linkData => {{
                    const sat1 = satellites[linkData.sat1_id];
                    const sat2 = satellites[linkData.sat2_id];
                    if (sat1 && sat2) {{
                        const geometry = new THREE.BufferGeometry().setFromPoints([
                            sat1.position.clone(),
                            sat2.position.clone()
                        ]);
                        const material = new THREE.LineBasicMaterial({{
                            color: 0x00ffff,
                            transparent: true,
                            opacity: 0.4
                        }});
                        const line = new THREE.Line(geometry, material);
                        scene.add(line);
                        commLinks.push(line);
                    }}
                }});
            }}
            
            // Update stats
            document.getElementById('frameNum').textContent = frameIndex;
            document.getElementById('satCount').textContent = Object.keys(frame.satellites).length;
            
            const covered = frame.ground_targets.filter(t => t.covered).length;
            const total = frame.ground_targets.length;
            document.getElementById('targetsCovered').textContent = `${{covered}}/${{total}}`;
            document.getElementById('coverage').textContent = `${{(covered/total*100).toFixed(1)}}%`;
            document.getElementById('commLinks').textContent = frame.comm_links.length;
            
            document.getElementById('frameInfo').textContent = `Frame ${{frameIndex}} / ${{frameData.length}}`;
            document.getElementById('progressFill').style.width = `${{(frameIndex/frameData.length*100)}}%`;
            
            earth.visible = showEarth;
            atmosphere.visible = showEarth;
        }}
        
        // Animation loop
        function animate() {{
            requestAnimationFrame(animate);
            
            if (isPlaying && frameData.length > 0) {{
                currentFrame += animationSpeed;
                if (currentFrame >= frameData.length) {{
                    currentFrame = 0;
                }}
                updateFrame(Math.floor(currentFrame));
            }}
            
            // Slow Earth rotation
            earth.rotation.y += 0.0005;
            atmosphere.rotation.y += 0.0003;
            
            renderer.render(scene, camera);
        }}
        
        // Controls
        document.getElementById('playPause').addEventListener('click', () => {{
            isPlaying = !isPlaying;
            document.getElementById('playPause').textContent = isPlaying ? '⏸️ Pause' : '▶️ Play';
        }});
        
        document.getElementById('reset').addEventListener('click', () => {{
            currentFrame = 0;
            updateFrame(0);
        }});
        
        document.getElementById('speed').addEventListener('input', (e) => {{
            animationSpeed = parseFloat(e.target.value);
            document.getElementById('speedValue').textContent = animationSpeed.toFixed(1) + 'x';
        }});
        
        document.getElementById('showTrajectories').addEventListener('change', (e) => {{
            showTrajectories = e.target.checked;
            updateFrame(Math.floor(currentFrame));
        }});
        
        document.getElementById('showTargets').addEventListener('change', (e) => {{
            showTargets = e.target.checked;
            updateFrame(Math.floor(currentFrame));
        }});
        
        document.getElementById('showLinks').addEventListener('change', (e) => {{
            showLinks = e.target.checked;
            updateFrame(Math.floor(currentFrame));
        }});
        
        document.getElementById('showEarth').addEventListener('change', (e) => {{
            showEarth = e.target.checked;
            earth.visible = showEarth;
            atmosphere.visible = showEarth;
        }});
        
        document.getElementById('viewTop').addEventListener('click', () => {{
            camera.position.set(0, 25000, 0);
            camera.lookAt(0, 0, 0);
        }});
        
        document.getElementById('viewSide').addEventListener('click', () => {{
            camera.position.set(25000, 0, 0);
            camera.lookAt(0, 0, 0);
        }});
        
        document.getElementById('viewFree').addEventListener('click', () => {{
            camera.position.set(15000, 10000, 20000);
            camera.lookAt(0, 0, 0);
        }});
        
        // Mouse controls
        let isDragging = false;
        let previousMousePosition = {{ x: 0, y: 0 }};
        
        document.addEventListener('mousedown', (e) => {{
            isDragging = true;
        }});
        
        document.addEventListener('mousemove', (e) => {{
            if (isDragging) {{
                const deltaX = e.clientX - previousMousePosition.x;
                const deltaY = e.clientY - previousMousePosition.y;
                
                const radius = camera.position.length();
                const theta = Math.atan2(camera.position.x, camera.position.z);
                const phi = Math.acos(camera.position.y / radius);
                
                const newTheta = theta - deltaX * 0.005;
                const newPhi = Math.max(0.1, Math.min(Math.PI - 0.1, phi - deltaY * 0.005));
                
                camera.position.x = radius * Math.sin(newPhi) * Math.sin(newTheta);
                camera.position.y = radius * Math.cos(newPhi);
                camera.position.z = radius * Math.sin(newPhi) * Math.cos(newTheta);
                camera.lookAt(0, 0, 0);
            }}
            
            previousMousePosition = {{ x: e.clientX, y: e.clientY }};
        }});
        
        document.addEventListener('mouseup', () => {{
            isDragging = false;
        }});
        
        // Zoom
        document.addEventListener('wheel', (e) => {{
            const factor = e.deltaY > 0 ? 1.1 : 0.9;
            camera.position.multiplyScalar(factor);
        }});
        
        // Window resize
        window.addEventListener('resize', () => {{
            camera.aspect = window.innerWidth / window.innerHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(window.innerWidth, window.innerHeight);
        }});
        
        // Initialize
        if (frameData.length > 0) {{
            updateFrame(0);
        }}
        animate();
    </script>
</body>
</html>"""
        
        return html
    
    def show(self, auto_open: bool = True):
        """
        Generate and display visualization.
        
        Args:
            auto_open: Automatically open in browser
        """
        output_path = self.generate_html()
        
        if auto_open:
            webbrowser.open(f'file://{os.path.abspath(output_path)}')
        
        return output_path
