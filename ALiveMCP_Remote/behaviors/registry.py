"""
Custom behavior registry: the one list of behaviors the host runs and the tools report.
"""

from .glide.engine import GlideEngine

BEHAVIOR_TYPES = (GlideEngine,)
