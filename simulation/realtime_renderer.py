"""
Real-time 3D Visualization with WebSocket streaming
Features realistic Earth with continents and detailed satellite models
"""

import json
import time
import threading
import numpy as np
from typing import Dict, List, Optional, Set
from dataclasses import dataclass
from flask import Flask, render_template_string, request
from flask_socketio import SocketIO, emit
from flask_cors import CORS


@dataclass
class SatelliteModel:
    """3D satellite model with solar panels"""
    id: int
    position: List[float]
    velocity: List[float]
    orientation: List[float]  # quaternion [x, y, z, w]
    solar_panel_angle: float
    fuel: float
    status: str  # 'active', 'idle', 'maneuvering'
    trail: List[List[float]]


@dataclass
class GroundTarget:
    """Ground target on Earth surface"""
    id: int
    position: List[float]
    latitude: float
    longitude: float
    covered: bool
    priority: float


class RealtimeRenderer:
    """Real-time WebSocket-based 3D renderer"""
    
    def __init__(self, earth_radius: float = 6_371_000.0, port: int = 5001):
        self.earth_radius = earth_radius
        self.scale_factor = 1e-6  # Convert to km for display
        self.port = port
        
        self.satellites: Dict[int, SatelliteModel] = {}
        self.ground_targets: List[GroundTarget] = []
        self.communication_links: List[Dict] = []
        
        self.app = Flask(__name__)
        CORS(self.app)
        self.socketio = SocketIO(self.app, cors_allowed_origins="*", async_mode='threading')
        
        self.running = False
        self.frame_count = 0
        self.simulation_time = 0.0
        
        self._setup_routes()
        self._setup_socketio()
        
    def _setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/')
        def index():
            return render_template_string(self._get_html_template())
        
    def _setup_socketio(self):
        """Setup WebSocket handlers"""
        
        @self.socketio.on('connect')
        def handle_connect():
            print(f"🔌 Client connected")
            # Send initial state
            self._emit_full_state()
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            print(f"🔌 Client disconnected")
        
        @self.socketio.on('request_state')
        def handle_request_state():
            self._emit_full_state()
    
    def start(self):
        """Start the real-time server"""
        self.running = True
        
        # Start server in background thread
        server_thread = threading.Thread(
            target=lambda: self.socketio.run(
                self.app,
                host='0.0.0.0',
                port=self.port,
                debug=False,
                use_reloader=False
            ),
            daemon=True
        )
        server_thread.start()
        
        print(f"🌍 Real-time 3D Visualization: http://localhost:{self.port}")
        print(f"   Open in your browser to see live satellite constellation!")
        
    def update_satellite(
        self,
        sat_id: int,
        position: np.ndarray,
        velocity: np.ndarray,
        fuel: float,
        status: str = 'active'
    ):
        """Update satellite state"""
        pos_scaled = [float(x * self.scale_factor) for x in position]
        vel_scaled = [float(x * self.scale_factor) for x in velocity]
        
        # Calculate orientation from velocity (satellite points in direction of travel)
        vel_norm = np.linalg.norm(velocity)
        if vel_norm > 0:
            forward = velocity / vel_norm
            # Simple orientation: align with velocity
            # For proper quaternion, we'd calculate from forward vector
            orientation = [0.0, 0.0, 0.0, 1.0]  # Identity for now
        else:
            orientation = [0.0, 0.0, 0.0, 1.0]
        
        # Solar panel angle rotates slowly
        solar_angle = (self.frame_count * 0.5) % 360
        
        if sat_id not in self.satellites:
            self.satellites[sat_id] = SatelliteModel(
                id=sat_id,
                position=pos_scaled,
                velocity=vel_scaled,
                orientation=orientation,
                solar_panel_angle=solar_angle,
                fuel=float(fuel),
                status=status,
                trail=[pos_scaled]
            )
        else:
            sat = self.satellites[sat_id]
            sat.position = pos_scaled
            sat.velocity = vel_scaled
            sat.orientation = orientation
            sat.solar_panel_angle = solar_angle
            sat.fuel = float(fuel)
            sat.status = status
            sat.trail.append(pos_scaled)
            
            # Keep trail length limited
            if len(sat.trail) > 100:
                sat.trail = sat.trail[-100:]
    
    def update_ground_target(
        self,
        target_id: int,
        position: np.ndarray,
        covered: bool = False,
        priority: float = 1.0
    ):
        """Update ground target"""
        pos_scaled = [float(x * self.scale_factor) for x in position]
        
        # Calculate lat/lon
        x, y, z = position
        r = np.linalg.norm(position)
        lat = np.arcsin(z / r) if r > 0 else 0
        lon = np.arctan2(y, x)
        
        target = GroundTarget(
            id=target_id,
            position=pos_scaled,
            latitude=float(np.degrees(lat)),
            longitude=float(np.degrees(lon)),
            covered=covered,
            priority=float(priority)
        )
        
        # Update or add
        if target_id < len(self.ground_targets):
            self.ground_targets[target_id] = target
        else:
            self.ground_targets.append(target)
    
    def update_communication_link(
        self,
        sat_id1: int,
        sat_id2: int,
        strength: float
    ):
        """Update communication link between satellites"""
        self.communication_links.append({
            'from': sat_id1,
            'to': sat_id2,
            'strength': float(strength)
        })
    
    def broadcast_frame(self):
        """Broadcast current frame to all connected clients"""
        if not self.running:
            return
        
        self.frame_count += 1
        self.simulation_time += 1.0  # Assuming 1 second per frame
        
        # Prepare frame data
        frame_data = {
            'frame': self.frame_count,
            'time': self.simulation_time,
            'satellites': [
                {
                    'id': sat.id,
                    'position': sat.position,
                    'velocity': sat.velocity,
                    'orientation': sat.orientation,
                    'solar_angle': sat.solar_panel_angle,
                    'fuel': sat.fuel,
                    'status': sat.status,
                    'trail': sat.trail[-20:]  # Last 20 points for trail
                }
                for sat in self.satellites.values()
            ],
            'targets': [
                {
                    'id': t.id,
                    'position': t.position,
                    'lat': t.latitude,
                    'lon': t.longitude,
                    'covered': t.covered,
                    'priority': t.priority
                }
                for t in self.ground_targets
            ],
            'links': self.communication_links
        }
        
        # Emit to all connected clients
        self.socketio.emit('frame_update', frame_data)
        
        # Clear communication links for next frame
        self.communication_links = []
    
    def _emit_full_state(self):
        """Send full current state to client"""
        self.broadcast_frame()
    
    def _get_html_template(self) -> str:
        """Generate HTML template with Three.js visualization"""
        return '''
<!DOCTYPE html>
<html>
<head>
    <title>AstroML - Real-time Satellite Constellation</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #000;
            color: #fff;
            overflow: hidden;
        }
        #container {
            width: 100vw;
            height: 100vh;
        }
        #info {
            position: absolute;
            top: 20px;
            left: 20px;
            background: rgba(0, 0, 0, 0.7);
            padding: 20px;
            border-radius: 10px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            max-width: 300px;
            z-index: 100;
        }
        #info h2 {
            margin: 0 0 15px 0;
            font-size: 1.5em;
            color: #00d4ff;
        }
        .stat {
            display: flex;
            justify-content: space-between;
            margin: 8px 0;
            padding: 8px 0;
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
        }
        .stat-label {
            color: #888;
        }
        .stat-value {
            color: #00d4ff;
            font-weight: bold;
        }
        #controls {
            position: absolute;
            bottom: 20px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(0, 0, 0, 0.7);
            padding: 15px 30px;
            border-radius: 50px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            display: flex;
            gap: 15px;
            z-index: 100;
        }
        .control-btn {
            background: rgba(0, 212, 255, 0.2);
            border: 1px solid #00d4ff;
            color: #00d4ff;
            padding: 10px 20px;
            border-radius: 20px;
            cursor: pointer;
            font-size: 14px;
            transition: all 0.3s;
        }
        .control-btn:hover {
            background: rgba(0, 212, 255, 0.4);
            transform: translateY(-2px);
        }
        .control-btn.active {
            background: #00d4ff;
            color: #000;
        }
        #connection-status {
            position: absolute;
            top: 20px;
            right: 20px;
            padding: 10px 20px;
            border-radius: 20px;
            background: rgba(0, 0, 0, 0.7);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            z-index: 100;
        }
        .status-dot {
            display: inline-block;
            width: 10px;
            height: 10px;
            border-radius: 50%;
            margin-right: 8px;
        }
        .connected { background: #00ff00; box-shadow: 0 0 10px #00ff00; }
        .disconnected { background: #ff0000; box-shadow: 0 0 10px #ff0000; }
    </style>
</head>
<body>
    <div id="container"></div>
    
    <div id="info">
        <h2>🛰️ AstroML</h2>
        <div class="stat">
            <span class="stat-label">Frame:</span>
            <span class="stat-value" id="frame">0</span>
        </div>
        <div class="stat">
            <span class="stat-label">Time:</span>
            <span class="stat-value" id="time">0s</span>
        </div>
        <div class="stat">
            <span class="stat-label">Satellites:</span>
            <span class="stat-value" id="sats">0</span>
        </div>
        <div class="stat">
            <span class="stat-label">Targets:</span>
            <span class="stat-value" id="targets">0</span>
        </div>
        <div class="stat">
            <span class="stat-label">Coverage:</span>
            <span class="stat-value" id="coverage">0%</span>
        </div>
        <div class="stat">
            <span class="stat-label">Links:</span>
            <span class="stat-value" id="links">0</span>
        </div>
    </div>
    
    <div id="connection-status">
        <span class="status-dot disconnected" id="status-dot"></span>
        <span id="status-text">Connecting...</span>
    </div>
    
    <div id="controls">
        <button class="control-btn active" id="btn-trails">Trails</button>
        <button class="control-btn active" id="btn-links">Links</button>
        <button class="control-btn active" id="btn-targets">Targets</button>
        <button class="control-btn" id="btn-grid">Grid</button>
    </div>

    <script>
        // Three.js setup
        const container = document.getElementById('container');
        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 1, 50000);
        camera.position.set(15000, 10000, 15000);
        
        const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
        renderer.setSize(window.innerWidth, window.innerHeight);
        renderer.setClearColor(0x000000, 1);
        container.appendChild(renderer.domElement);
        
        // Lighting
        const ambientLight = new THREE.AmbientLight(0x404040, 0.5);
        scene.add(ambientLight);
        
        const sunLight = new THREE.DirectionalLight(0xffffff, 1.0);
        sunLight.position.set(50000, 0, 0);
        scene.add(sunLight);
        
        // Add point light for better satellite visibility
        const pointLight = new THREE.PointLight(0xffffff, 0.5, 50000);
        pointLight.position.set(0, 10000, 10000);
        scene.add(pointLight);
        
        // Earth with realistic texture
        const earthRadius = 6371;
        const earthGeometry = new THREE.SphereGeometry(earthRadius, 64, 64);
        
        // Load Earth texture (Blue Marble)
        const textureLoader = new THREE.TextureLoader();
        const earthTexture = textureLoader.load(
            'https://raw.githubusercontent.com/mrdoob/three.js/master/examples/textures/planets/earth_atmos_2048.jpg',
            () => console.log('Earth texture loaded')
        );
        const bumpTexture = textureLoader.load(
            'https://raw.githubusercontent.com/mrdoob/three.js/master/examples/textures/planets/earth_normal_2048.jpg'
        );
        const specularTexture = textureLoader.load(
            'https://raw.githubusercontent.com/mrdoob/three.js/master/examples/textures/planets/earth_specular_2048.jpg'
        );
        
        const earthMaterial = new THREE.MeshPhongMaterial({
            map: earthTexture,
            bumpMap: bumpTexture,
            bumpScale: 100,
            specularMap: specularTexture,
            specular: new THREE.Color(0x333333),
            shininess: 25
        });
        
        const earth = new THREE.Mesh(earthGeometry, earthMaterial);
        scene.add(earth);
        
        // Clouds layer
        const cloudsGeometry = new THREE.SphereGeometry(earthRadius + 20, 64, 64);
        const cloudsTexture = textureLoader.load(
            'https://raw.githubusercontent.com/mrdoob/three.js/master/examples/textures/planets/earth_clouds_1024.png'
        );
        const cloudsMaterial = new THREE.MeshPhongMaterial({
            map: cloudsTexture,
            transparent: true,
            opacity: 0.4
        });
        const clouds = new THREE.Mesh(cloudsGeometry, cloudsMaterial);
        scene.add(clouds);
        
        // Atmosphere glow
        const atmosphereGeometry = new THREE.SphereGeometry(earthRadius + 100, 64, 64);
        const atmosphereMaterial = new THREE.ShaderMaterial({
            vertexShader: `
                varying vec3 vNormal;
                void main() {
                    vNormal = normalize(normalMatrix * normal);
                    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
                }
            `,
            fragmentShader: `
                varying vec3 vNormal;
                void main() {
                    float intensity = pow(0.7 - dot(vNormal, vec3(0.0, 0.0, 1.0)), 2.0);
                    gl_FragColor = vec4(0.3, 0.6, 1.0, 1.0) * intensity;
                }
            `,
            side: THREE.BackSide,
            blending: THREE.AdditiveBlending,
            transparent: true
        });
        const atmosphere = new THREE.Mesh(atmosphereGeometry, atmosphereMaterial);
        scene.add(atmosphere);
        
        // Starfield
        const starsGeometry = new THREE.BufferGeometry();
        const starVertices = [];
        for (let i = 0; i < 10000; i++) {
            const x = (Math.random() - 0.5) * 100000;
            const y = (Math.random() - 0.5) * 100000;
            const z = (Math.random() - 0.5) * 100000;
            starVertices.push(x, y, z);
        }
        starsGeometry.setAttribute('position', new THREE.Float32BufferAttribute(starVertices, 3));
        const starsMaterial = new THREE.PointsMaterial({ color: 0xffffff, size: 5 });
        const stars = new THREE.Points(starsGeometry, starsMaterial);
        scene.add(stars);
        
        // Controls
        const controls = new THREE.OrbitControls(camera, renderer.domElement);
        controls.enableDamping = true;
        controls.dampingFactor = 0.05;
        controls.minDistance = 7000;
        controls.maxDistance = 30000;
        
        // Satellite and target storage
        const satelliteObjects = {};
        const targetObjects = {};
        const linkObjects = [];
        const trailObjects = {};
        
        // Toggle states
        let showTrails = true;
        let showLinks = true;
        let showTargets = true;
        let showGrid = false;
        
        // Create satellite model with solar panels
        function createSatelliteModel() {
            const satellite = new THREE.Group();
            
            // Main body (rectangular)
            const bodyGeometry = new THREE.BoxGeometry(60, 40, 40);
            const bodyMaterial = new THREE.MeshPhongMaterial({ 
                color: 0xcccccc,
                metalness: 0.8,
                roughness: 0.2
            });
            const body = new THREE.Mesh(bodyGeometry, bodyMaterial);
            satellite.add(body);
            
            // Solar panels
            const panelGeometry = new THREE.BoxGeometry(120, 60, 2);
            const panelMaterial = new THREE.MeshPhongMaterial({ 
                color: 0x1a237e,
                emissive: 0x0d47a1,
                emissiveIntensity: 0.2
            });
            
            const leftPanel = new THREE.Mesh(panelGeometry, panelMaterial);
            leftPanel.position.set(-90, 0, 0);
            satellite.add(leftPanel);
            
            const rightPanel = new THREE.Mesh(panelGeometry, panelMaterial);
            rightPanel.position.set(90, 0, 0);
            satellite.add(rightPanel);
            
            // Antenna
            const antennaGeometry = new THREE.CylinderGeometry(2, 2, 30);
            const antennaMaterial = new THREE.MeshPhongMaterial({ color: 0xffd700 });
            const antenna = new THREE.Mesh(antennaGeometry, antennaMaterial);
            antenna.position.set(0, 35, 0);
            satellite.add(antenna);
            
            // Add point light for satellite
            const satLight = new THREE.PointLight(0x00d4ff, 0.5, 500);
            satellite.add(satLight);
            
            return satellite;
        }
        
        // WebSocket connection
        const socket = io();
        
        socket.on('connect', () => {
            document.getElementById('status-dot').className = 'status-dot connected';
            document.getElementById('status-text').textContent = 'Connected';
            console.log('Connected to server');
        });
        
        socket.on('disconnect', () => {
            document.getElementById('status-dot').className = 'status-dot disconnected';
            document.getElementById('status-text').textContent = 'Disconnected';
            console.log('Disconnected from server');
        });
        
        socket.on('frame_update', (data) => {
            updateScene(data);
        });
        
        function updateScene(data) {
            // Update stats
            document.getElementById('frame').textContent = data.frame;
            document.getElementById('time').textContent = data.time.toFixed(0) + 's';
            document.getElementById('sats').textContent = data.satellites.length;
            document.getElementById('targets').textContent = data.targets.length;
            
            const covered = data.targets.filter(t => t.covered).length;
            const coverage = data.targets.length > 0 ? (covered / data.targets.length * 100).toFixed(1) : 0;
            document.getElementById('coverage').textContent = coverage + '%';
            document.getElementById('links').textContent = data.links.length;
            
            // Update satellites
            data.satellites.forEach(sat => {
                if (!satelliteObjects[sat.id]) {
                    satelliteObjects[sat.id] = createSatelliteModel();
                    scene.add(satelliteObjects[sat.id]);
                    
                    // Create trail
                    const trailGeometry = new THREE.BufferGeometry();
                    const trailMaterial = new THREE.LineBasicMaterial({ 
                        color: 0x00d4ff,
                        transparent: true,
                        opacity: 0.6
                    });
                    trailObjects[sat.id] = new THREE.Line(trailGeometry, trailMaterial);
                    scene.add(trailObjects[sat.id]);
                }
                
                const satObj = satelliteObjects[sat.id];
                satObj.position.set(sat.position[0], sat.position[1], sat.position[2]);
                
                // Rotate satellite based on velocity
                if (sat.velocity) {
                    const vel = new THREE.Vector3(...sat.velocity);
                    if (vel.length() > 0) {
                        satObj.lookAt(satObj.position.clone().add(vel));
                    }
                }
                
                // Rotate solar panels
                const panels = satObj.children.filter(c => c.geometry.type === 'BoxGeometry' && c.geometry.parameters.width === 120);
                panels.forEach(panel => {
                    panel.rotation.y = sat.solar_angle * Math.PI / 180;
                });
                
                // Update trail
                if (showTrails && sat.trail && sat.trail.length > 1) {
                    const positions = sat.trail.flatMap(p => p);
                    trailObjects[sat.id].geometry.setAttribute(
                        'position',
                        new THREE.Float32BufferAttribute(positions, 3)
                    );
                    trailObjects[sat.id].visible = true;
                } else {
                    trailObjects[sat.id].visible = false;
                }
            });
            
            // Update targets
            data.targets.forEach(target => {
                if (!targetObjects[target.id]) {
                    const targetGeometry = new THREE.ConeGeometry(100, 200, 8);
                    const targetMaterial = new THREE.MeshBasicMaterial({ 
                        color: 0xff6600,
                        transparent: true,
                        opacity: 0.8
                    });
                    const targetMesh = new THREE.Mesh(targetGeometry, targetMaterial);
                    
                    targetMesh.position.set(target.position[0], target.position[1], target.position[2]);
                    targetMesh.lookAt(0, 0, 0);
                    targetMesh.rotateX(Math.PI);
                    
                    targetObjects[target.id] = targetMesh;
                    scene.add(targetMesh);
                }
                
                const targetMesh = targetObjects[target.id];
                targetMesh.material.color.setHex(target.covered ? 0x00ff00 : 0xff6600);
                targetMesh.visible = showTargets;
            });
            
            // Update communication links
            linkObjects.forEach(link => scene.remove(link));
            linkObjects.length = 0;
            
            if (showLinks) {
                data.links.forEach(link => {
                    const sat1 = satelliteObjects[link.from];
                    const sat2 = satelliteObjects[link.to];
                    if (sat1 && sat2) {
                        const points = [sat1.position, sat2.position];
                        const linkGeometry = new THREE.BufferGeometry().setFromPoints(points);
                        const linkMaterial = new THREE.LineBasicMaterial({
                            color: 0x00ff00,
                            transparent: true,
                            opacity: link.strength * 0.5
                        });
                        const linkLine = new THREE.Line(linkGeometry, linkMaterial);
                        scene.add(linkLine);
                        linkObjects.push(linkLine);
                    }
                });
            }
        }
        
        // Control buttons
        document.getElementById('btn-trails').addEventListener('click', () => {
            showTrails = !showTrails;
            document.getElementById('btn-trails').classList.toggle('active');
        });
        
        document.getElementById('btn-links').addEventListener('click', () => {
            showLinks = !showLinks;
            document.getElementById('btn-links').classList.toggle('active');
        });
        
        document.getElementById('btn-targets').addEventListener('click', () => {
            showTargets = !showTargets;
            document.getElementById('btn-targets').classList.toggle('active');
            Object.values(targetObjects).forEach(t => t.visible = showTargets);
        });
        
        document.getElementById('btn-grid').addEventListener('click', () => {
            showGrid = !showGrid;
            document.getElementById('btn-grid').classList.toggle('active');
            // Grid implementation would go here
        });
        
        // Animation loop
        function animate() {
            requestAnimationFrame(animate);
            
            // Rotate Earth and clouds slowly
            earth.rotation.y += 0.0005;
            clouds.rotation.y += 0.0007;
            
            controls.update();
            renderer.render(scene, camera);
        }
        
        // Handle window resize
        window.addEventListener('resize', () => {
            camera.aspect = window.innerWidth / window.innerHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(window.innerWidth, window.innerHeight);
        });
        
        animate();
    </script>
</body>
</html>
'''


# Convenience function for easy integration
def create_realtime_renderer(port: int = 5001) -> RealtimeRenderer:
    """Create and start a real-time renderer"""
    renderer = RealtimeRenderer(port=port)
    renderer.start()
    return renderer
