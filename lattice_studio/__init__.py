"""
Bioinspired Lattice Studio - 生物启发式晶格结构生成系统

集成以下项目功能:
- Bioinspired123D: 自然语言→3D建模
- blender-tpms: TPMS表面生成
- LatticeWorks: 梯度晶格
- CadQuery: 参数化CAD建模
- Artisan-Core: 高级晶格建模
"""

__version__ = "1.0.0"
__author__ = "Bioinspired Lattice Studio"

from .tpms import TPMSEngine, TPMS_TYPE
from .lattices import StrutLattice, GeometricLattice
from .bioinspired import BioStructure, BIO_STRUCTURE_TYPE
from .gradient import GradientField, GRADIENT_TYPE
from .boolean import BooleanEngine
from .export import ModelExporter
from .validation import MeshValidator

__all__ = [
    "TPMSEngine",
    "TPMS_TYPE",
    "StrutLattice", 
    "GeometricLattice",
    "BioStructure",
    "BIO_STRUCTURE_TYPE",
    "GradientField",
    "GRADIENT_TYPE",
    "BooleanEngine",
    "ModelExporter",
    "MeshValidator",
]
