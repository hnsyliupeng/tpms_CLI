"""
TPMS (Triply Periodic Minimal Surface) 生成引擎

实现多种TPMS表面类型，支持:
- 基础TPMS: Gyroid, Schwarz P/D, Neovius, IWP等
- 梯度变化: 线性、径向、角度梯度
- 坐标系统: 笛卡尔、圆柱、球坐标

数学基础:
- 单元尺寸 L, 波数 k = 2π/L
- 等值面提取用于表面生成
"""

import numpy as np
from typing import Callable, Tuple, Optional, Union, Dict, List
from dataclasses import dataclass, field
from enum import Enum
import json


class TPMS_TYPE(Enum):
    """TPMS表面类型枚举"""
    GYROID = "gyroid"
    SCHWARZ_P = "schwarzP"
    SCHWARZ_D = "schwarzD"
    NEOVIUS = "neovius"
    SCHOEN_IWP = "schoenIWP"
    SCHOEN_FRD = "schoenFRD"
    FISCHER_KOCH_S = "fischerKochS"
    PMY = "pmy"
    HONEYCOMB = "honeycomb"
    LIDINOID = "lidinoid"
    SPLIT_P = "split_p"
    SC = "SC"
    I = "I"
    P = "P"
    P_W = "P_W"
    DOUBLE_GYROID = "double_gyroid"
    G_PRIME = "Gprime"
    DOUBLE_DIAMOND = "double_diamond"
    D_PRIME = "Dprime"
    DOUBLE_P = "doubleP"
    OCTO = "OCTO"
    PN = "PN"
    KP = "KP"
    FRD = "FRD"
    SPLIT_P_ALT = "splitP"


@dataclass
class TPMSConfig:
    """TPMS配置参数"""
    surface_type: TPMS_TYPE = TPMS_TYPE.GYROID
    cell_size: Union[float, Tuple[float, float, float]] = 1.0
    repeat_cell: Union[int, Tuple[int, int, int]] = 1
    resolution: int = 40
    offset: float = 0.0
    phase_shift: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    part: str = "sheet"  # sheet, upper_skeletal, lower_skeletal, surface
    coordinate_system: str = "cartesian"  # cartesian, cylindrical, spherical
    radius: float = 1.0  # 用于圆柱和球坐标


class TPMSSurfaceFunctions:
    """TPMS表面函数定义"""
    
    @staticmethod
    def gyroid(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Gyroid表面: sin(x)cos(y) + sin(y)cos(z) + sin(z)cos(x)"""
        return np.sin(x) * np.cos(y) + np.sin(y) * np.cos(z) + np.sin(z) * np.cos(x)
    
    @staticmethod
    def schwarzP(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Schwarz Primitive表面: cos(x) + cos(y) + cos(z)"""
        return np.cos(x) + np.cos(y) + np.cos(z)
    
    @staticmethod
    def schwarzD(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Schwarz Diamond表面"""
        return (np.sin(x) * np.sin(y) * np.sin(z) +
                np.sin(x) * np.cos(y) * np.cos(z) +
                np.cos(x) * np.sin(y) * np.cos(z) +
                np.cos(x) * np.cos(y) * np.sin(z))
    
    @staticmethod
    def neovius(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Neovius表面"""
        return 3 * (np.cos(x) + np.cos(y) + np.cos(z)) + 4 * np.cos(x) * np.cos(y) * np.cos(z)
    
    @staticmethod
    def schoenIWP(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Schoen's IWP表面"""
        return (2 * (np.cos(x) * np.cos(y) + np.cos(y) * np.cos(z) + np.cos(z) * np.cos(x)) -
                (np.cos(2 * x) + np.cos(2 * y) + np.cos(2 * z)))
    
    @staticmethod
    def schoenFRD(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Schoen's FRD表面"""
        return (4 * np.cos(x) * np.cos(y) * np.cos(z) -
                (np.cos(2 * x) * np.cos(2 * y) +
                 np.cos(2 * y) * np.cos(2 * z) +
                 np.cos(2 * z) * np.cos(2 * x)))
    
    @staticmethod
    def fischerKochS(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Fischer-Koch表面"""
        return (np.cos(2 * x) * np.sin(y) * np.cos(z) +
                np.cos(x) * np.cos(2 * y) * np.sin(z) +
                np.sin(x) * np.cos(y) * np.cos(2 * z))
    
    @staticmethod
    def pmy(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Primitive My表面"""
        return (2 * np.cos(x) * np.cos(y) * np.cos(z) +
                np.sin(2 * x) * np.sin(y) +
                np.sin(x) * np.sin(2 * z) +
                np.sin(2 * y) * np.sin(z))
    
    @staticmethod
    def honeycomb(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Honeycomb表面"""
        return np.sin(x) * np.cos(y + np.pi / 2.0) + np.sin(y + np.pi / 2.0) + np.cos(z)
    
    @staticmethod
    def lidinoid(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Lidinoid表面"""
        return (0.5 * (np.sin(2 * x) * np.cos(y) * np.sin(z) +
                       np.sin(2 * y) * np.cos(z) * np.sin(x) +
                       np.sin(2 * z) * np.cos(x) * np.sin(y)) -
                0.5 * (np.cos(2 * x) * np.cos(2 * y) +
                       np.cos(2 * y) * np.cos(2 * z) +
                       np.cos(2 * z) * np.cos(2 * x)) + 0.3)
    
    @staticmethod
    def split_p(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Split P表面"""
        return (1.1 * (np.sin(2 * x) * np.cos(y) * np.sin(z) +
                       np.sin(2 * y) * np.cos(z) * np.sin(x) +
                       np.sin(2 * z) * np.cos(x) * np.sin(y)) -
                0.2 * (np.cos(2 * x) * np.cos(2 * y) +
                       np.cos(2 * y) * np.cos(2 * z) +
                       np.cos(2 * z) * np.cos(2 * x)) -
                0.4 * (np.cos(2 * x) + np.cos(2 * y) + np.cos(2 * z)))
    
    @staticmethod
    def SC(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """SC表面"""
        return (2 * (np.cos(x) + np.cos(y) + np.cos(z)) +
                np.cos(x) * np.cos(y) + np.cos(y) * np.cos(z) + np.cos(z) * np.cos(x))
    
    @staticmethod
    def I(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """I表面"""
        return np.cos(x) * np.cos(y) + np.cos(y) * np.cos(z) + np.cos(z) * np.cos(x)
    
    @staticmethod
    def P(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """P表面"""
        return np.sin(x) + np.sin(y) + np.sin(z)
    
    @staticmethod
    def P_W(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """P_W表面"""
        return (4 * (np.cos(x) * np.cos(y) + np.cos(y) * np.cos(z) + np.cos(z) * np.cos(x)) -
                3 * np.cos(x) * np.cos(y) * np.cos(z))
    
    @staticmethod
    def double_gyroid(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Double Gyroid表面"""
        return (2.75 * (np.sin(2 * x) * np.sin(z) * np.cos(y) +
                        np.sin(2 * y) * np.sin(x) * np.cos(z) +
                        np.sin(2 * z) * np.sin(y) * np.cos(x)) -
                (np.cos(2 * x) * np.cos(2 * y) +
                 np.cos(2 * y) * np.cos(2 * z) +
                 np.cos(2 * z) * np.cos(2 * x)))
    
    @staticmethod
    def Gprime(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """G'表面"""
        return (5 * (np.sin(2 * x) * np.sin(z) * np.cos(y) +
                     np.sin(2 * y) * np.sin(x) * np.cos(z) +
                     np.sin(2 * z) * np.sin(y) * np.cos(x)) +
                np.cos(2 * x) * np.cos(2 * y) +
                np.cos(2 * y) * np.cos(2 * z) +
                np.cos(2 * z) * np.cos(2 * x))
    
    @staticmethod
    def double_diamond(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Double Diamond表面"""
        return (np.sin(2 * x) * np.sin(2 * y) +
                np.sin(2 * y) * np.sin(2 * z) +
                np.sin(2 * x) * np.sin(2 * z) +
                np.cos(2 * x) * np.cos(2 * y) * np.cos(2 * z))
    
    @staticmethod
    def Dprime(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """D'表面"""
        return (np.sin(x) * np.sin(y) * np.sin(z) +
                np.cos(x) * np.cos(y) * np.cos(z) -
                (np.cos(2 * x) * np.cos(2 * y) +
                 np.cos(2 * y) * np.cos(2 * z) +
                 np.cos(2 * z) * np.cos(2 * x)) - 0.4)
    
    @staticmethod
    def doubleP(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Double P表面"""
        return (0.5 * (np.cos(x) * np.cos(y) + np.cos(y) * np.cos(z) + np.cos(z) * np.cos(x)) +
                0.2 * (np.cos(2 * x) + np.cos(2 * y) + np.cos(2 * z)))
    
    @staticmethod
    def OCTO(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """OCTO表面"""
        return (4 * (np.cos(x) * np.cos(y) + np.cos(y) * np.cos(z) + np.cos(z) * np.cos(x)) -
                2.8 * np.cos(x) * np.cos(y) * np.cos(z) +
                (np.cos(x) + np.cos(y) + np.cos(z)) + 1.5)
    
    @staticmethod
    def PN(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """PN表面"""
        return (0.6 * np.cos(x) * np.cos(y) * np.cos(z) +
                0.4 * (np.cos(x) + np.cos(y) + np.cos(z)) +
                0.2 * np.cos(2 * x) * np.cos(2 * y) * np.cos(2 * z) +
                0.2 * (np.cos(2 * x) + np.cos(2 * y) + np.cos(2 * z)) +
                0.1 * (np.cos(3 * x) + np.cos(3 * y) + np.cos(3 * z)) +
                0.2 * (np.cos(x) * np.cos(y) + np.cos(y) * np.cos(z) + np.cos(z) * np.cos(x)))
    
    @staticmethod
    def KP(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """KP表面"""
        return (0.6 * (np.cos(x) + np.cos(y) + np.cos(z)) +
                0.7 * (np.cos(x) * np.cos(y) + np.cos(y) * np.cos(z) + np.cos(z) * np.cos(x)) -
                0.9 * np.cos(2 * x) * np.cos(2 * y) * np.cos(2 * z) + 0.4)
    
    @staticmethod
    def FRD(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """FRD表面"""
        return (8 * np.cos(x) * np.cos(y) * np.cos(z) +
                np.cos(2 * x) * np.cos(2 * y) * np.cos(2 * z) -
                np.cos(2 * x) * np.cos(2 * y) +
                np.cos(2 * y) * np.cos(2 * z) +
                np.cos(2 * z) * np.cos(2 * x))
    
    @staticmethod
    def splitP(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Split P表面 (alternative)"""
        return (1.1 * (np.sin(2 * x) * np.sin(z) * np.cos(y) +
                       np.sin(2 * y) * np.sin(x) * np.cos(z) +
                       np.sin(2 * z) * np.sin(y) * np.cos(x)) -
                0.2 * (np.cos(2 * x) * np.cos(2 * y) +
                       np.cos(2 * y) * np.cos(2 * z) +
                       np.cos(2 * z) * np.cos(2 * x)) -
                0.4 * (np.cos(x) + np.cos(y) + np.cos(z)))


class TPMSEngine:
    """
    TPMS生成引擎
    
    支持多种TPMS表面类型、坐标系统和梯度变化
    """
    
    SURFACE_FUNCTIONS = {
        TPMS_TYPE.GYROID: TPMSSurfaceFunctions.gyroid,
        TPMS_TYPE.SCHWARZ_P: TPMSSurfaceFunctions.schwarzP,
        TPMS_TYPE.SCHWARZ_D: TPMSSurfaceFunctions.schwarzD,
        TPMS_TYPE.NEOVIUS: TPMSSurfaceFunctions.neovius,
        TPMS_TYPE.SCHOEN_IWP: TPMSSurfaceFunctions.schoenIWP,
        TPMS_TYPE.SCHOEN_FRD: TPMSSurfaceFunctions.schoenFRD,
        TPMS_TYPE.FISCHER_KOCH_S: TPMSSurfaceFunctions.fischerKochS,
        TPMS_TYPE.PMY: TPMSSurfaceFunctions.pmy,
        TPMS_TYPE.HONEYCOMB: TPMSSurfaceFunctions.honeycomb,
        TPMS_TYPE.LIDINOID: TPMSSurfaceFunctions.lidinoid,
        TPMS_TYPE.SPLIT_P: TPMSSurfaceFunctions.split_p,
        TPMS_TYPE.SC: TPMSSurfaceFunctions.SC,
        TPMS_TYPE.I: TPMSSurfaceFunctions.I,
        TPMS_TYPE.P: TPMSSurfaceFunctions.P,
        TPMS_TYPE.P_W: TPMSSurfaceFunctions.P_W,
        TPMS_TYPE.DOUBLE_GYROID: TPMSSurfaceFunctions.double_gyroid,
        TPMS_TYPE.G_PRIME: TPMSSurfaceFunctions.Gprime,
        TPMS_TYPE.DOUBLE_DIAMOND: TPMSSurfaceFunctions.double_diamond,
        TPMS_TYPE.D_PRIME: TPMSSurfaceFunctions.Dprime,
        TPMS_TYPE.DOUBLE_P: TPMSSurfaceFunctions.doubleP,
        TPMS_TYPE.OCTO: TPMSSurfaceFunctions.OCTO,
        TPMS_TYPE.PN: TPMSSurfaceFunctions.PN,
        TPMS_TYPE.KP: TPMSSurfaceFunctions.KP,
        TPMS_TYPE.FRD: TPMSSurfaceFunctions.FRD,
        TPMS_TYPE.SPLIT_P_ALT: TPMSSurfaceFunctions.splitP,
    }
    
    def __init__(self, config: Optional[TPMSConfig] = None):
        """
        初始化TPMS引擎
        
        Args:
            config: TPMS配置参数
        """
        self.config = config or TPMSConfig()
        self._validate_config()
        
        # 缓存计算结果
        self._grid = None
        self._field = None
        self._vertices = None
        self._faces = None
    
    def _validate_config(self):
        """验证配置参数"""
        # 标准化cell_size
        if isinstance(self.config.cell_size, (int, float)):
            self.config.cell_size = (self.config.cell_size,) * 3
        elif len(self.config.cell_size) != 3:
            raise ValueError("cell_size must be a float or a tuple of 3 floats")
        
        # 标准化repeat_cell
        if isinstance(self.config.repeat_cell, int):
            self.config.repeat_cell = (self.config.repeat_cell,) * 3
        elif len(self.config.repeat_cell) != 3:
            raise ValueError("repeat_cell must be an int or a tuple of 3 ints")
    
    def get_surface_function(self) -> Callable:
        """获取当前配置的表面函数"""
        return self.SURFACE_FUNCTIONS.get(self.config.surface_type, 
                                          TPMSSurfaceFunctions.gyroid)
    
    def compute_field(self, 
                       gradient_func: Optional[Callable] = None) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        计算TPMS场
        
        Args:
            gradient_func: 可选的梯度函数，用于修改offset
            
        Returns:
            (x, y, z, field): 坐标网格和场值
        """
        cell_size = self.config.cell_size
        repeat_cell = self.config.repeat_cell
        resolution = self.config.resolution
        phase_shift = self.config.phase_shift
        
        # 创建网格
        x_range = np.linspace(-0.5 * cell_size[0] * repeat_cell[0],
                              0.5 * cell_size[0] * repeat_cell[0],
                              resolution * repeat_cell[0])
        y_range = np.linspace(-0.5 * cell_size[1] * repeat_cell[1],
                              0.5 * cell_size[1] * repeat_cell[1],
                              resolution * repeat_cell[1])
        z_range = np.linspace(-0.5 * cell_size[2] * repeat_cell[2],
                              0.5 * cell_size[2] * repeat_cell[2],
                              resolution * repeat_cell[2])
        
        x, y, z = np.meshgrid(x_range, y_range, z_range, indexing='ij')
        
        # 坐标变换（根据坐标系统）
        if self.config.coordinate_system == "cylindrical":
            x_t, y_t, z_t = self._to_cylindrical(x, y, z)
        elif self.config.coordinate_system == "spherical":
            x_t, y_t, z_t = self._to_spherical(x, y, z)
        else:
            x_t, y_t, z_t = x, y, z
        
        # 计算波数
        k_x, k_y, k_z = 2.0 * np.pi / np.array(cell_size)
        
        # 应用相位偏移
        x_k = k_x * (x_t + phase_shift[0])
        y_k = k_y * (y_t + phase_shift[1])
        z_k = k_z * (z_t + phase_shift[2])
        
        # 计算表面场
        surface_func = self.get_surface_function()
        field = surface_func(x_k, y_k, z_k)
        
        # 应用梯度offset
        if gradient_func is not None:
            offset_field = gradient_func(x, y, z)
        else:
            offset_field = self.config.offset
        
        # 存储网格和场
        self._grid = (x, y, z)
        self._field = field
        
        return x, y, z, field
    
    def _to_cylindrical(self, x: np.ndarray, y: np.ndarray, z: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """转换到圆柱坐标"""
        rho = np.sqrt(x**2 + y**2) + self.config.radius
        theta = np.arctan2(y, x)
        
        # 对于圆柱TPMS，需要调整坐标映射
        x_new = rho
        y_new = theta
        z_new = z
        
        return x_new, y_new, z_new
    
    def _to_spherical(self, x: np.ndarray, y: np.ndarray, z: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """转换到球坐标"""
        rho = np.sqrt(x**2 + y**2 + z**2) + self.config.radius
        theta = np.arccos(z / (rho + 1e-10))
        phi = np.arctan2(y, x)
        
        return rho, theta, phi
    
    def generate_mesh(self, 
                      iso_value: float = 0.0,
                      gradient_func: Optional[Callable] = None) -> Dict:
        """
        生成TPMS网格数据
        
        使用Marching Cubes算法提取等值面
        
        Args:
            iso_value: 等值面值
            gradient_func: 梯度函数
            
        Returns:
            包含vertices, faces, normals的字典
        """
        try:
            from skimage import measure
        except ImportError:
            raise ImportError("scikit-image is required for mesh generation. Install with: pip install scikit-image")
        
        x, y, z, field = self.compute_field(gradient_func)
        
        # 应用offset
        if isinstance(self.config.offset, (int, float)):
            offset = self.config.offset
        else:
            offset = 0.0
        
        if self.config.part == "sheet":
            # 片状结构：在等值面两侧偏移
            lower_field = field + 0.5 * offset
            upper_field = field - 0.5 * offset
            # 使用中间值
            extract_field = field
        elif self.config.part == "upper_skeletal":
            extract_field = field - 0.5 * offset
            iso_value = -iso_value
        elif self.config.part == "lower_skeletal":
            extract_field = field + 0.5 * offset
        else:
            extract_field = field
        
        # Marching Cubes提取表面
        verts, faces, normals, values = measure.marching_cubes(
            extract_field, 
            level=iso_value,
            spacing=(x[1,0,0] - x[0,0,0],
                     y[0,1,0] - y[0,0,0],
                     z[0,0,1] - z[0,0,0])
        )
        
        # 平移坐标
        verts[:, 0] += x.min()
        verts[:, 1] += y.min()
        verts[:, 2] += z.min()
        
        self._vertices = verts
        self._faces = faces
        self._normals = normals
        
        return {
            'vertices': verts,
            'faces': faces,
            'normals': normals,
            'field': field
        }
    
    def generate_voxel(self, 
                       threshold: float = 0.0,
                       gradient_func: Optional[Callable] = None) -> np.ndarray:
        """
        生成体素表示
        
        Args:
            threshold: 阈值
            gradient_func: 梯度函数
            
        Returns:
            二值体素数组
        """
        x, y, z, field = self.compute_field(gradient_func)
        
        # 根据part类型确定阈值
        if self.config.part == "sheet":
            offset = self.config.offset if isinstance(self.config.offset, (int, float)) else 0.0
            voxel = np.abs(field) <= offset / 2
        elif self.config.part == "upper_skeletal":
            voxel = field >= threshold
        else:  # lower_skeletal
            voxel = field <= threshold
        
        return voxel.astype(np.uint8)
    
    def get_metadata(self) -> Dict:
        """获取模型元数据"""
        return {
            'type': 'TPMS',
            'surface_type': self.config.surface_type.value,
            'cell_size': self.config.cell_size,
            'repeat_cell': self.config.repeat_cell,
            'resolution': self.config.resolution,
            'offset': self.config.offset,
            'phase_shift': self.config.phase_shift,
            'part': self.config.part,
            'coordinate_system': self.config.coordinate_system,
        }


def create_tpms_gradient_linear(axis: str = 'z', 
                                 min_offset: float = 0.1,
                                 max_offset: float = 1.0) -> Callable:
    """
    创建线性梯度函数
    
    Args:
        axis: 梯度方向 ('x', 'y', 'z')
        min_offset: 最小偏移
        max_offset: 最大偏移
        
    Returns:
        梯度函数
    """
    def gradient(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        if axis == 'x':
            t = (x - x.min()) / (x.max() - x.min() + 1e-10)
        elif axis == 'y':
            t = (y - y.min()) / (y.max() - y.min() + 1e-10)
        else:  # z
            t = (z - z.min()) / (z.max() - z.min() + 1e-10)
        
        return min_offset + (max_offset - min_offset) * t
    
    return gradient


def create_tpms_gradient_radial(center: Tuple[float, float, float] = (0, 0, 0),
                                 min_offset: float = 0.1,
                                 max_offset: float = 1.0,
                                 max_radius: float = 1.0) -> Callable:
    """
    创建径向梯度函数
    
    Args:
        center: 中心点
        min_offset: 最小偏移
        max_offset: 最大偏移
        max_radius: 最大半径
        
    Returns:
        梯度函数
    """
    cx, cy, cz = center
    
    def gradient(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        r = np.sqrt((x - cx)**2 + (y - cy)**2 + (z - cz)**2)
        t = np.clip(r / max_radius, 0, 1)
        return min_offset + (max_offset - min_offset) * t
    
    return gradient


def create_tpms_gradient_twist(axis: Tuple[float, float, float] = (0, 0, 1),
                                angle_per_unit: float = np.pi) -> Callable:
    """
    创建扭曲梯度函数
    
    Args:
        axis: 扭曲轴
        angle_per_unit: 每单位长度的扭转角
        
    Returns:
        梯度函数
    """
    axis = np.array(axis)
    axis = axis / (np.linalg.norm(axis) + 1e-10)
    
    def gradient(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        # 投影到轴上
        projection = x * axis[0] + y * axis[1] + z * axis[2]
        angle = angle_per_unit * projection
        
        # 返回相位偏移
        return angle
    
    return gradient
