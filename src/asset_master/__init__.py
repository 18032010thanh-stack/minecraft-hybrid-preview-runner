"""On-demand Java resource import; no assets, renders or rights are implied.

The core modules have no Blender dependency. Import ``blender`` only in Blender.
"""
from .packs import AssetPack, PackStack
from .models import ModelResolver
from .nbt import read_nbt, read_structure
from .metrics import Metrics
from .registry import AssetRegistry, Rights

__all__ = ["AssetPack", "PackStack", "ModelResolver", "read_nbt",
           "read_structure", "Metrics", "AssetRegistry", "Rights"]
__version__ = "1.0.0-candidate"
