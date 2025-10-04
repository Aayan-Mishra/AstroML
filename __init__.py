"""
AstroML: Autonomous Multi-Agent Satellite Orchestration System
"""

__version__ = "1.0.0"
__author__ = "AstroML Team"
__description__ = "State-of-the-art AI orchestration system for satellite networks"

from agents import BaseSatelliteAgent, PPOAgent, DDPGAgent
from orchestration import AstroMLOrchestrator
from simulation import SatelliteEnvironment, Visualizer3D
from utils import (
    OrbitalMechanics,
    RewardFunction,
    SafetyConstraints,
    PerformanceLogger
)

__all__ = [
    'BaseSatelliteAgent',
    'PPOAgent',
    'DDPGAgent',
    'AstroMLOrchestrator',
    'SatelliteEnvironment',
    'Visualizer3D',
    'OrbitalMechanics',
    'RewardFunction',
    'SafetyConstraints',
    'PerformanceLogger'
]
