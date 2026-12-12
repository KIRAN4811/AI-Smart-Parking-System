"""
Intelligent Vehicle Placement Engine
====================================

Automated engine for placing transparent RGBA vehicle PNGs onto calibrated
parking slots from SQLite database (parking_slots table) on the frozen reference map parking_map.png.
"""

from .config import PlacementConfig, OccupancyMode
from .template_loader import VehicleTemplateLoader, LoadedVehicleTemplate
from .slot_transformer import SlotVehicleTransformer, TransformedVehicle
from .occupancy_manager import OccupancyManager
from .composer import PlacementComposer
from .generator import PlacementEngine

__version__ = "1.0.0"

__all__ = [
    "PlacementConfig",
    "OccupancyMode",
    "VehicleTemplateLoader",
    "LoadedVehicleTemplate",
    "SlotVehicleTransformer",
    "TransformedVehicle",
    "OccupancyManager",
    "PlacementComposer",
    "PlacementEngine",
]
