"""
NASA-Grade Real-time 3D Visualization with WebSocket streaming
Mission Control quality UI with professional HUD overlay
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
    """NASA-Grade Real-time WebSocket-based 3D renderer"""
    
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
            print(f"🔌 Client connected - Mission Control Online")
            self._emit_full_state()
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            print(f"🔌 Client disconnected - Mission Control Offline")
        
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
        
        print(f"\n{'='*70}")
        print(f"🚀 NASA-GRADE MISSION CONTROL - ONLINE")
        print(f"{'='*70}")
        print(f"\n🌐 Mission Control Interface: http://localhost:{self.port}")
        print(f"📡 WebSocket Server: ACTIVE")
        print(f"🛰️  Constellation Tracking: ENABLED")
        print(f"\n{'='*70}\n")
    
    def update_satellite(self, sat_id: int, position: List[float], velocity: List[float],
                        fuel: float, status: str = 'active'):
        """Update satellite state"""
        if sat_id not in self.satellites:
            self.satellites[sat_id] = SatelliteModel(
                id=sat_id,
                position=position,
                velocity=velocity,
                orientation=[0, 0, 0, 1],
                solar_panel_angle=0.0,
                fuel=fuel,
                status=status,
                trail=[]
            )
        else:
            sat = self.satellites[sat_id]
            sat.position = position
            sat.velocity = velocity
            sat.fuel = fuel
            sat.status = status
            
            # Update solar panel angle (slowly rotating)
            sat.solar_panel_angle = (sat.solar_panel_angle + 0.01) % (2 * np.pi)
            
            # Compute orientation from velocity
            vel_norm = np.linalg.norm(velocity)
            if vel_norm > 0:
                vel_unit = np.array(velocity) / vel_norm
                z_axis = np.array([0, 0, 1])
                axis = np.cross(z_axis, vel_unit)
                axis_norm = np.linalg.norm(axis)
                if axis_norm > 1e-6:
                    axis = axis / axis_norm
                    angle = np.arccos(np.clip(np.dot(z_axis, vel_unit), -1, 1))
                    sat.orientation = [*axis.tolist(), angle]
            
            # Update trail (keep last 100 points)
            sat.trail.append(position[:])
            if len(sat.trail) > 100:
                sat.trail.pop(0)
    
    def update_ground_target(self, target_id: int, position: List[float],
                            covered: bool, priority: float = 1.0):
        """Update ground target state"""
        # Calculate lat/lon
        x, y, z = position
        r = np.sqrt(x**2 + y**2 + z**2)
        if r > 0:
            lat = np.degrees(np.arcsin(z / r))
            lon = np.degrees(np.arctan2(y, x))
        else:
            lat, lon = 0, 0
        
        # Update or create target
        if target_id < len(self.ground_targets):
            target = self.ground_targets[target_id]
            target.position = position
            target.covered = covered
            target.priority = priority
            target.latitude = lat
            target.longitude = lon
        else:
            while len(self.ground_targets) <= target_id:
                self.ground_targets.append(None)
            self.ground_targets[target_id] = GroundTarget(
                id=target_id,
                position=position,
                latitude=lat,
                longitude=lon,
                covered=covered,
                priority=priority
            )
    
    def update_communication_link(self, sat_id1: int, sat_id2: int, strength: float):
        """Add a communication link between satellites"""
        self.communication_links.append({
            'from': sat_id1,
            'to': sat_id2,
            'strength': strength
        })
    
    def broadcast_frame(self):
        """Broadcast current frame to all connected clients"""
        self.frame_count += 1
        self.simulation_time += 1.0
        
        # Prepare data
        satellites_data = [
            {
                'id': sat_id,
                'position': sat.position,
                'velocity': sat.velocity,
                'orientation': sat.orientation,
                'solar_panel_angle': sat.solar_panel_angle,
                'fuel': sat.fuel,
                'status': sat.status,
                'trail': sat.trail[-20:]  # Send last 20 points
            }
            for sat_id, sat in self.satellites.items()
        ]
        
        targets_data = [
            {
                'id': target.id,
                'position': target.position,
                'covered': target.covered,
                'priority': target.priority,
                'latitude': target.latitude,
                'longitude': target.longitude
            }
            for target in self.ground_targets if target is not None
        ]
        
        # Calculate coverage
        covered_count = sum(1 for t in self.ground_targets if t is not None and t.covered)
        total_targets = len([t for t in self.ground_targets if t is not None])
        coverage_percent = (covered_count / total_targets * 100) if total_targets > 0 else 0
        
        # Emit frame data
        self.socketio.emit('frame_update', {
            'frame': self.frame_count,
            'time': self.simulation_time,
            'satellites': satellites_data,
            'targets': targets_data,
            'links': self.communication_links,
            'stats': {
                'total_satellites': len(self.satellites),
                'active_satellites': sum(1 for s in self.satellites.values() if s.status == 'active'),
                'coverage_percent': coverage_percent,
                'covered_targets': covered_count,
                'total_targets': total_targets,
                'active_links': len(self.communication_links)
            }
        })
        
        # Clear links for next frame
        self.communication_links = []
    
    def _emit_full_state(self):
        """Emit complete current state"""
        self.broadcast_frame()
    
    def _get_html_template(self) -> str:
        """Generate NASA-grade HTML template with Three.js visualization"""
        return '''
<!DOCTYPE html>
<html>
<head>
    <title>NASA AstroML - Mission Control</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;500;700;900&family=Rajdhani:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
    <style>
        @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.7; } }
        @keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }
        @keyframes pulse-indicator { 0%, 100% { transform: scale(1); opacity: 1; } 50% { transform: scale(1.2); opacity: 0.7; } }
        @keyframes scan { 0% { transform: translateY(-100%); } 100% { transform: translateY(100%); } }
        @keyframes slideIn { from { transform: translateY(-20px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }
        
        * { margin: 0; padding: 0; box-sizing: border-box; }
        
        body {
            font-family: 'Rajdhani', sans-serif;
            background: #000;
            color: #fff;
            overflow: hidden;
        }
        
        #container { width: 100vw; height: 100vh; }
        
        /* NASA-style HUD overlay */
        #hud-container {
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            pointer-events: none;
            z-index: 100;
        }
        
        /* Mission Header */
        #mission-header {
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            background: linear-gradient(180deg, rgba(0,33,71,0.95) 0%, rgba(0,33,71,0.7) 100%);
            border-bottom: 2px solid #0B3D91;
            padding: 15px 30px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            backdrop-filter: blur(10px);
            animation: slideIn 0.8s ease-out;
        }
        
        #mission-title {
            font-family: 'Orbitron', monospace;
            font-size: 24px;
            font-weight: 700;
            color: #FC3D21;
            text-transform: uppercase;
            letter-spacing: 3px;
            text-shadow: 0 0 10px rgba(252, 61, 33, 0.5);
        }
        
        #mission-logo { font-size: 32px; animation: pulse 2s ease-in-out infinite; }
        
        #mission-time {
            font-family: 'Orbitron', monospace;
            font-size: 18px;
            color: #00D4FF;
            letter-spacing: 2px;
        }
        
        /* Telemetry Panel - Left Side */
        #telemetry-panel {
            position: absolute;
            top: 80px;
            left: 20px;
            width: 320px;
            background: linear-gradient(135deg, rgba(11,61,145,0.9) 0%, rgba(0,33,71,0.95) 100%);
            border: 2px solid #0B3D91;
            border-radius: 8px;
            padding: 20px;
            backdrop-filter: blur(10px);
            box-shadow: 0 4px 20px rgba(11, 61, 145, 0.4), inset 0 0 20px rgba(0, 212, 255, 0.1);
            animation: slideIn 0.8s ease-out 0.2s both;
        }
        
        .panel-header {
            font-family: 'Orbitron', monospace;
            font-size: 16px;
            font-weight: 700;
            color: #FC3D21;
            text-transform: uppercase;
            letter-spacing: 2px;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 2px solid rgba(252, 61, 33, 0.3);
        }
        
        .telemetry-item {
            display: flex;
            justify-content: space-between;
            margin: 12px 0;
            padding: 8px 0;
            border-bottom: 1px solid rgba(0, 212, 255, 0.2);
        }
        
        .telemetry-label {
            font-size: 14px;
            font-weight: 600;
            color: #A0A0A0;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        
        .telemetry-value {
            font-family: 'Orbitron', monospace;
            font-size: 16px;
            font-weight: 500;
            color: #00D4FF;
            text-shadow: 0 0 5px rgba(0, 212, 255, 0.5);
        }
        
        .telemetry-value.critical { color: #FC3D21; animation: blink 1s ease-in-out infinite; }
        .telemetry-value.good { color: #7FFF00; }
        
        /* Status Indicators */
        .status-indicator {
            display: inline-block;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            margin-right: 8px;
            animation: pulse-indicator 1.5s ease-in-out infinite;
        }
        
        .status-indicator.active { background: #7FFF00; box-shadow: 0 0 10px #7FFF00; }
        .status-indicator.warning { background: #FFA500; box-shadow: 0 0 10px #FFA500; }
        .status-indicator.critical { background: #FC3D21; box-shadow: 0 0 10px #FC3D21; }
        
        /* Mission Stats - Right Side */
        #mission-stats {
            position: absolute;
            top: 80px;
            right: 20px;
            width: 280px;
            background: linear-gradient(135deg, rgba(11,61,145,0.9) 0%, rgba(0,33,71,0.95) 100%);
            border: 2px solid #0B3D91;
            border-radius: 8px;
            padding: 20px;
            backdrop-filter: blur(10px);
            box-shadow: 0 4px 20px rgba(11, 61, 145, 0.4), inset 0 0 20px rgba(0, 212, 255, 0.1);
            animation: slideIn 0.8s ease-out 0.4s both;
        }
        
        .stat-box {
            background: rgba(0, 212, 255, 0.1);
            border: 1px solid rgba(0, 212, 255, 0.3);
            border-radius: 6px;
            padding: 15px;
            margin: 10px 0;
            text-align: center;
        }
        
        .stat-value {
            font-family: 'Orbitron', monospace;
            font-size: 32px;
            font-weight: 700;
            color: #00D4FF;
            text-shadow: 0 0 15px rgba(0, 212, 255, 0.8);
        }
        
        .stat-label {
            font-size: 12px;
            font-weight: 600;
            color: #A0A0A0;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-top: 5px;
        }
        
        /* Controls Panel - Bottom */
        #controls-panel {
            position: absolute;
            bottom: 20px;
            left: 50%;
            transform: translateX(-50%);
            background: linear-gradient(135deg, rgba(11,61,145,0.9) 0%, rgba(0,33,71,0.95) 100%);
            border: 2px solid #0B3D91;
            border-radius: 50px;
            padding: 15px 30px;
            backdrop-filter: blur(10px);
            pointer-events: all;
            display: flex;
            gap: 15px;
            animation: slideIn 0.8s ease-out 0.6s both;
        }
        
        .control-button {
            padding: 10px 20px;
            background: linear-gradient(135deg, #0B3D91 0%, #002147 100%);
            color: #00D4FF;
            border: 2px solid #0B3D91;
            border-radius: 25px;
            cursor: pointer;
            font-family: 'Rajdhani', sans-serif;
            font-size: 14px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 1px;
            transition: all 0.3s ease;
            box-shadow: 0 2px 10px rgba(11, 61, 145, 0.3);
        }
        
        .control-button:hover {
            background: linear-gradient(135deg, #FC3D21 0%, #C41E3A 100%);
            border-color: #FC3D21;
            color: #fff;
            box-shadow: 0 4px 20px rgba(252, 61, 33, 0.6);
            transform: translateY(-2px);
        }
        
        .control-button.active {
            background: linear-gradient(135deg, #7FFF00 0%, #32CD32 100%);
            border-color: #7FFF00;
            color: #000;
            box-shadow: 0 0 20px rgba(127, 255, 0, 0.6);
        }
        
        /* Connection Status - Bottom Left */
        #connection-status {
            position: absolute;
            bottom: 20px;
            left: 20px;
            background: linear-gradient(135deg, rgba(11,61,145,0.9) 0%, rgba(0,33,71,0.95) 100%);
            border: 2px solid #0B3D91;
            border-radius: 25px;
            padding: 12px 20px;
            backdrop-filter: blur(10px);
            font-family: 'Orbitron', monospace;
            font-size: 14px;
            display: flex;
            align-items: center;
            animation: slideIn 0.8s ease-out 0.8s both;
        }
        
        #connection-status.connected { border-color: #7FFF00; }
        #connection-status.disconnected { border-color: #FC3D21; }
        
        /* Scan lines effect */
        #scanlines {
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: repeating-linear-gradient(
                0deg,
                rgba(0, 212, 255, 0.03) 0px,
                transparent 2px,
                transparent 4px
            );
            pointer-events: none;
            animation: scan 8s linear infinite;
            opacity: 0.3;
        }
    </style>
</head>
<body>
    <div id="container"></div>
    
    <!-- NASA-Grade HUD Overlay -->
    <div id="hud-container">
        <!-- Scan lines -->
        <div id="scanlines"></div>
        
        <!-- Mission Header -->
        <div id="mission-header">
            <div id="mission-logo">🛰️</div>
            <div id="mission-title">AstroML Mission Control</div>
            <div id="mission-time">00:00:00 MET</div>
        </div>
        
        <!-- Telemetry Panel -->
        <div id="telemetry-panel">
            <div class="panel-header">📡 CONSTELLATION STATUS</div>
            <div class="telemetry-item">
                <span class="telemetry-label">Frame</span>
                <span class="telemetry-value" id="stat-frame">0</span>
            </div>
            <div class="telemetry-item">
                <span class="telemetry-label">Satellites</span>
                <span class="telemetry-value good" id="stat-sats">0</span>
            </div>
            <div class="telemetry-item">
                <span class="telemetry-label">Active</span>
                <span class="telemetry-value good" id="stat-active">0</span>
            </div>
            <div class="telemetry-item">
                <span class="telemetry-label">Targets</span>
                <span class="telemetry-value" id="stat-targets">0/0</span>
            </div>
            <div class="telemetry-item">
                <span class="telemetry-label">Comm Links</span>
                <span class="telemetry-value" id="stat-links">0</span>
            </div>
        </div>
        
        <!-- Mission Stats -->
        <div id="mission-stats">
            <div class="panel-header">📊 MISSION METRICS</div>
            <div class="stat-box">
                <div class="stat-value" id="stat-coverage">0%</div>
                <div class="stat-label">Coverage</div>
            </div>
            <div class="stat-box">
                <div class="stat-value" id="stat-time">00:00</div>
                <div class="stat-label">Mission Time</div>
            </div>
        </div>
        
        <!-- Controls -->
        <div id="controls-panel">
            <button class="control-button active" id="btn-trails">Trails</button>
            <button class="control-button active" id="btn-links">Links</button>
            <button class="control-button active" id="btn-targets">Targets</button>
            <button class="control-button active" id="btn-panels">Panels</button>
        </div>
        
        <!-- Connection Status -->
        <div id="connection-status" class="disconnected">
            <span class="status-indicator critical"></span>
            <span>TELEMETRY: <span id="conn-text">OFFLINE</span></span>
        </div>
    </div>

    <script>
        // Three.js Setup
        let scene, camera, renderer, controls;
        let earth, cloudLayer, satellites = {}, targets = [], links = [];
        let showTrails = true, showLinks = true, showTargets = true, showPanels = true;
        
        // Socket.io
        const socket = io();
        
        // NASA Constants
        const EARTH_RADIUS = 6371;
        const SAT_SCALE = 50;
        
        function init() {
            // Scene
            scene = new THREE.Scene();
            scene.background = new THREE.Color(0x000000);
            
            // Camera
            camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 1, 50000);
            camera.position.set(15000, 10000, 15000);
            
            // Renderer
            renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
            renderer.setSize(window.innerWidth, window.innerHeight);
            renderer.setPixelRatio(window.devicePixelRatio);
            document.getElementById('container').appendChild(renderer.domElement);
            
            // Controls
            controls = new THREE.OrbitControls(camera, renderer.domElement);
            controls.enableDamping = true;
            controls.dampingFactor = 0.05;
            controls.minDistance = 7000;
            controls.maxDistance = 30000;
            
            // Lights
            const ambientLight = new THREE.AmbientLight(0x404040, 0.5);
            scene.add(ambientLight);
            
            const sunLight = new THREE.DirectionalLight(0xffffff, 1.5);
            sunLight.position.set(5, 3, 5).normalize();
            scene.add(sunLight);
            
            // Create Earth
            createEarth();
            
            // Create starfield
            createStarfield();
            
            // Event listeners
            window.addEventListener('resize', onWindowResize, false);
            document.getElementById('btn-trails').addEventListener('click', () => toggleControl('trails'));
            document.getElementById('btn-links').addEventListener('click', () => toggleControl('links'));
            document.getElementById('btn-targets').addEventListener('click', () => toggleControl('targets'));
            document.getElementById('btn-panels').addEventListener('click', () => toggleControl('panels'));
            
            // Start animation
            animate();
        }
        
        function createEarth() {
            // Earth sphere with Blue Marble texture
            const geometry = new THREE.SphereGeometry(EARTH_RADIUS, 64, 64);
            const texture = new THREE.TextureLoader().load('https://cdn.jsdelivr.net/gh/mrdoob/three.js@r128/examples/textures/planets/earth_atmos_2048.jpg');
            const bumpMap = new THREE.TextureLoader().load('https://cdn.jsdelivr.net/gh/mrdoob/three.js@r128/examples/textures/planets/earth_normal_2048.jpg');
            const specularMap = new THREE.TextureLoader().load('https://cdn.jsdelivr.net/gh/mrdoob/three.js@r128/examples/textures/planets/earth_specular_2048.jpg');
            
            const material = new THREE.MeshPhongMaterial({
                map: texture,
                bumpMap: bumpMap,
                bumpScale: 30,
                specularMap: specularMap,
                specular: new THREE.Color(0x333333),
                shininess: 25
            });
            
            earth = new THREE.Mesh(geometry, material);
            scene.add(earth);
            
            // Cloud layer
            const cloudGeometry = new THREE.SphereGeometry(EARTH_RADIUS + 50, 64, 64);
            const cloudTexture = new THREE.TextureLoader().load('https://cdn.jsdelivr.net/gh/mrdoob/three.js@r128/examples/textures/planets/earth_clouds_1024.png');
            const cloudMaterial = new THREE.MeshPhongMaterial({
                map: cloudTexture,
                transparent: true,
                opacity: 0.4,
                depthWrite: false
            });
            
            cloudLayer = new THREE.Mesh(cloudGeometry, cloudMaterial);
            scene.add(cloudLayer);
            
            // Atmospheric glow
            const glowGeometry = new THREE.SphereGeometry(EARTH_RADIUS + 200, 64, 64);
            const glowMaterial = new THREE.ShaderMaterial({
                uniforms: {},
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
                        float intensity = pow(0.7 - dot(vNormal, vec3(0, 0, 1.0)), 2.0);
                        gl_FragColor = vec4(0.3, 0.6, 1.0, 1.0) * intensity;
                    }
                `,
                side: THREE.BackSide,
                blending: THREE.AdditiveBlending,
                transparent: true
            });
            
            const glow = new THREE.Mesh(glowGeometry, glowMaterial);
            scene.add(glow);
        }
        
        function createStarfield() {
            const starGeometry = new THREE.BufferGeometry();
            const starPositions = [];
            
            for (let i = 0; i < 10000; i++) {
                const x = (Math.random() - 0.5) * 50000;
                const y = (Math.random() - 0.5) * 50000;
                const z = (Math.random() - 0.5) * 50000;
                starPositions.push(x, y, z);
            }
            
            starGeometry.setAttribute('position', new THREE.Float32BufferAttribute(starPositions, 3));
            
            const starMaterial = new THREE.PointsMaterial({
                color: 0xffffff,
                size: 2,
                transparent: true,
                opacity: 0.8
            });
            
            const starField = new THREE.Points(starGeometry, starMaterial);
            scene.add(starField);
        }
        
        function createSatellite(id) {
            const group = new THREE.Group();
            
            // Main body
            const bodyGeometry = new THREE.BoxGeometry(SAT_SCALE * 0.6, SAT_SCALE * 0.4, SAT_SCALE * 0.4);
            const bodyMaterial = new THREE.MeshPhongMaterial({
                color: 0x888888,
                metalness: 0.8,
                roughness: 0.2
            });
            const body = new THREE.Mesh(bodyGeometry, bodyMaterial);
            group.add(body);
            
            // Solar panels
            const panelGeometry = new THREE.BoxGeometry(SAT_SCALE * 1.2, SAT_SCALE * 0.6, SAT_SCALE * 0.02);
            const panelMaterial = new THREE.MeshPhongMaterial({
                color: 0x000066,
                emissive: 0x000033,
                metalness: 0.5
            });
            
            const leftPanel = new THREE.Mesh(panelGeometry, panelMaterial);
            leftPanel.position.x = -SAT_SCALE * 0.9;
            group.add(leftPanel);
            
            const rightPanel = new THREE.Mesh(panelGeometry, panelMaterial);
            rightPanel.position.x = SAT_SCALE * 0.9;
            group.add(rightPanel);
            
            // Light
            const light = new THREE.PointLight(0x00d4ff, 0.5, 500);
            group.add(light);
            
            // Trail line
            const trailGeometry = new THREE.BufferGeometry();
            const trailMaterial = new THREE.LineBasicMaterial({
                color: 0x00d4ff,
                transparent: true,
                opacity: 0.6,
                linewidth: 2
            });
            const trail = new THREE.Line(trailGeometry, trailMaterial);
            
            scene.add(group);
            scene.add(trail);
            
            return { group, trail, leftPanel, rightPanel, light };
        }
        
        function updateSatellite(satData) {
            if (!satellites[satData.id]) {
                satellites[satData.id] = createSatellite(satData.id);
            }
            
            const sat = satellites[satData.id];
            const [x, y, z] = satData.position.map(p => p * 1e-3);
            
            sat.group.position.set(x, y, z);
            
            // Update panels
            if (showPanels) {
                sat.leftPanel.rotation.y = satData.solar_panel_angle;
                sat.rightPanel.rotation.y = satData.solar_panel_angle;
            }
            
            // Update trail
            if (showTrails && satData.trail && satData.trail.length > 1) {
                const positions = satData.trail.flatMap(p => p.map(v => v * 1e-3));
                sat.trail.geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
                sat.trail.visible = true;
            } else {
                sat.trail.visible = false;
            }
            
            // Status color
            if (satData.fuel < 10) {
                sat.light.color.setHex(0xff3d21);
            } else {
                sat.light.color.setHex(0x00d4ff);
            }
        }
        
        function updateTargets(targetsData) {
            // Clear old targets
            targets.forEach(t => scene.remove(t));
            targets = [];
            
            if (!showTargets) return;
            
            targetsData.forEach(targetData => {
                const [x, y, z] = targetData.position.map(p => p * 1e-3);
                const geometry = new THREE.SphereGeometry(100, 16, 16);
                const material = new THREE.MeshBasicMaterial({
                    color: targetData.covered ? 0x7fff00 : 0xff6600,
                    transparent: true,
                    opacity: targetData.covered ? 0.7 : 0.5
                });
                const target = new THREE.Mesh(geometry, material);
                target.position.set(x, y, z);
                scene.add(target);
                targets.push(target);
            });
        }
        
        function updateLinks(linksData) {
            // Clear old links
            links.forEach(l => scene.remove(l));
            links = [];
            
            if (!showLinks) return;
            
            linksData.forEach(linkData => {
                const sat1 = satellites[linkData.from];
                const sat2 = satellites[linkData.to];
                if (sat1 && sat2) {
                    const geometry = new THREE.BufferGeometry().setFromPoints([
                        sat1.group.position,
                        sat2.group.position
                    ]);
                    const material = new THREE.LineBasicMaterial({
                        color: 0x7fff00,
                        transparent: true,
                        opacity: linkData.strength * 0.6
                    });
                    const line = new THREE.Line(geometry, material);
                    scene.add(line);
                    links.push(line);
                }
            });
        }
        
        function updateStats(stats) {
            document.getElementById('stat-frame').textContent = stats.frame || 0;
            document.getElementById('stat-sats').textContent = stats.total_satellites || 0;
            document.getElementById('stat-active').textContent = stats.active_satellites || 0;
            document.getElementById('stat-targets').textContent = 
                `${stats.covered_targets || 0}/${stats.total_targets || 0}`;
            document.getElementById('stat-links').textContent = stats.active_links || 0;
            document.getElementById('stat-coverage').textContent = 
                `${(stats.coverage_percent || 0).toFixed(1)}%`;
            
            // Update mission time
            const minutes = Math.floor((stats.time || 0) / 60);
            const seconds = Math.floor((stats.time || 0) % 60);
            document.getElementById('stat-time').textContent = 
                `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
            
            // Update header time (Mission Elapsed Time)
            const hours = Math.floor(minutes / 60);
            const mins = minutes % 60;
            document.getElementById('mission-time').textContent = 
                `${String(hours).padStart(2, '0')}:${String(mins).padStart(2, '0')}:${String(seconds).padStart(2, '0')} MET`;
        }
        
        function toggleControl(type) {
            const btn = document.getElementById(`btn-${type}`);
            btn.classList.toggle('active');
            
            switch(type) {
                case 'trails':
                    showTrails = !showTrails;
                    break;
                case 'links':
                    showLinks = !showLinks;
                    break;
                case 'targets':
                    showTargets = !showTargets;
                    break;
                case 'panels':
                    showPanels = !showPanels;
                    break;
            }
        }
        
        function animate() {
            requestAnimationFrame(animate);
            
            // Rotate Earth and clouds slowly
            earth.rotation.y += 0.0005;
            cloudLayer.rotation.y += 0.0006;
            
            controls.update();
            renderer.render(scene, camera);
        }
        
        function onWindowResize() {
            camera.aspect = window.innerWidth / window.innerHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(window.innerWidth, window.innerHeight);
        }
        
        // Socket handlers
        socket.on('connect', () => {
            console.log('🚀 Mission Control Connected');
            document.getElementById('connection-status').className = 'connected';
            document.getElementById('conn-text').textContent = 'ONLINE';
            document.querySelector('#connection-status .status-indicator').className = 'status-indicator active';
        });
        
        socket.on('disconnect', () => {
            console.log('📡 Mission Control Disconnected');
            document.getElementById('connection-status').className = 'disconnected';
            document.getElementById('conn-text').textContent = 'OFFLINE';
            document.querySelector('#connection-status .status-indicator').className = 'status-indicator critical';
        });
        
        socket.on('frame_update', (data) => {
            data.satellites.forEach(updateSatellite);
            updateTargets(data.targets);
            updateLinks(data.links);
            updateStats({ ...data.stats, frame: data.frame, time: data.time });
        });
        
        // Initialize
        init();
    </script>
</body>
</html>
        '''


def create_realtime_renderer(earth_radius: float = 6_371_000.0, port: int = 5001) -> RealtimeRenderer:
    """Factory function to create and start a real-time renderer"""
    renderer = RealtimeRenderer(earth_radius, port)
    renderer.start()
    return renderer
