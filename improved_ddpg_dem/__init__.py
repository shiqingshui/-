"""
Improved DDPG with Decision Evaluation Module (DEM)

Implementation of the improved DDPG algorithm for 2D navigation
with obstacle avoidance using Decision Evaluation Module.
"""

__version__ = '1.0.0'
__author__ = 'DEM-DDPG Research Team'

from . import env
from . import agent
from . import dem
from . import viz

__all__ = ['env', 'agent', 'dem', 'viz']
