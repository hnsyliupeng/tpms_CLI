"""
梯度场和坐标变换

实现:
- 线性梯度
- 径向梯度
- 扭曲变换
- 场融合操作
"""

import numpy as np
from typing import Callable, Tuple, Optional, Union, Dict, List
from dataclasses import dataclass
from enum import Enum


class GRADIENT_TYPE(Enum):
    """梯度类型"""
    LINEAR = "linear"
    RADIAL = "radial"
    ANGULAR = "angular"
    SPHERICAL = "spherical"
    CYLINDRICAL = "cylindrical"
    CUSTOM = "custom"


@dataclass
class GradientConfig:
    """梯度配置"""
    gradient_type: GRADIENT_TYPE = GRADIENT_TYPE.LINEAR
    min_value: float = 0.1
    max_value: float = 1.0
    direction: Tuple[float, float, float] = (0, 0, 1)  # 线性梯度方向
    center: Tuple[float, float, float] = (0, 0, 0)  # 径向梯度中心
    max_radius: float = 1.0
    twist_axis: Tuple[float, float, float] = (0, 0, 1)
    twist_angle: float = np.pi
    custom_function: Optional[Callable] = None


class GradientField:
    """
    梯度场生成器
    
    创建各种类型的梯度场用于TPMS偏移或晶格密度变化
    """
    
    def __init__(self, config: Optional[GradientConfig] = None):
        self.config = config or GradientConfig()
    
    def create_linear_gradient(self) -> Callable:
        """
        创建线性梯度函数
        
        用于沿特定方向改变孔隙率或结构厚度
        
        Returns:
            梯度函数 f(x, y, z) -> value
        """
        direction = np.array(self.config.direction)
        direction = direction / (np.linalg.norm(direction) + 1e-10)
        min_val = self.config.min_value
        max_val = self.config.max_value
        
        def gradient(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
            # 投影到方向向量
            projection = (x * direction[0] + y * direction[1] + z * direction[2])
            
            # 归一化到[0, 1]
            t = (projection - projection.min()) / (projection.max() - projection.min() + 1e-10)
            
            return min_val + (max_val - min_val) * t
        
        return gradient
    
    def create_radial_gradient(self) -> Callable:
        """
        创建径向梯度函数
        
        从中心向外渐变
        
        Returns:
            梯度函数
        """
        center = np.array(self.config.center)
        min_val = self.config.min_value
        max_val = self.config.max_value
        max_radius = self.config.max_radius
        
        def gradient(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
            # 到中心的距离
            r = np.sqrt((x - center[0])**2 + (y - center[1])**2 + (z - center[2])**2)
            
            # 归一化
            t = np.clip(r / max_radius, 0, 1)
            
            return min_val + (max_val - min_val) * t
        
        return gradient
    
    def create_spherical_gradient(self) -> Callable:
        """
        创建球形梯度函数
        
        三维球形渐变
        
        Returns:
            梯度函数
        """
        center = np.array(self.config.center)
        min_val = self.config.min_value
        max_val = self.config.max_value
        max_radius = self.config.max_radius
        
        def gradient(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
            r = np.sqrt((x - center[0])**2 + (y - center[1])**2 + (z - center[2])**2)
            t = np.clip(r / max_radius, 0, 1)
            
            # 使用smoothstep进行平滑过渡
            t = t * t * (3 - 2 * t)
            
            return min_val + (max_val - min_val) * t
        
        return gradient
    
    def create_cylindrical_gradient(self) -> Callable:
        """
        创建圆柱梯度函数
        
        在XY平面径向渐变，Z方向均匀
        
        Returns:
            梯度函数
        """
        center = np.array(self.config.center)
        min_val = self.config.min_value
        max_val = self.config.max_value
        max_radius = self.config.max_radius
        
        def gradient(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
            # 只在XY平面计算距离
            r = np.sqrt((x - center[0])**2 + (y - center[1])**2)
            t = np.clip(r / max_radius, 0, 1)
            
            return min_val + (max_val - min_val) * t
        
        return gradient
    
    def create_angular_gradient(self) -> Callable:
        """
        创建角度梯度函数
        
        围绕Z轴的角度渐变
        
        Returns:
            梯度函数
        """
        min_val = self.config.min_value
        max_val = self.config.max_value
        
        def gradient(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
            # 计算角度
            theta = np.arctan2(y, x)
            
            # 归一化到[0, 1]
            t = (theta + np.pi) / (2 * np.pi)
            
            return min_val + (max_val - min_val) * t
        
        return gradient
    
    def create_twist_gradient(self) -> Callable:
        """
        创建扭曲梯度函数
        
        沿轴扭曲
        
        Returns:
            梯度函数
        """
        axis = np.array(self.config.twist_axis)
        axis = axis / (np.linalg.norm(axis) + 1e-10)
        angle_per_unit = self.config.twist_angle
        
        def gradient(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
            # 投影到扭曲轴
            projection = x * axis[0] + y * axis[1] + z * axis[2]
            
            # 扭曲角度
            theta = angle_per_unit * projection
            
            # 返回扭曲后的相位
            return theta
        
        return gradient
    
    def create_custom_gradient(self) -> Callable:
        """
        创建自定义梯度函数
        
        Returns:
            用户提供的自定义函数
        """
        if self.config.custom_function is None:
            raise ValueError("Custom function not provided")
        
        return self.config.custom_function
    
    def get_gradient(self) -> Callable:
        """
        根据配置获取梯度函数
        
        Returns:
            梯度函数
        """
        creators = {
            GRADIENT_TYPE.LINEAR: self.create_linear_gradient,
            GRADIENT_TYPE.RADIAL: self.create_radial_gradient,
            GRADIENT_TYPE.SPHERICAL: self.create_spherical_gradient,
            GRADIENT_TYPE.CYLINDRICAL: self.create_cylindrical_gradient,
            GRADIENT_TYPE.ANGULAR: self.create_angular_gradient,
            GRADIENT_TYPE.CUSTOM: self.create_custom_gradient,
        }
        
        creator = creators.get(self.config.gradient_type)
        if creator is None:
            raise ValueError(f"Unsupported gradient type: {self.config.gradient_type}")
        
        return creator()


class FieldMerger:
    """
    场融合操作
    
    用于合并多个晶格场，实现平滑过渡
    """
    
    @staticmethod
    def linear_blend(field1: np.ndarray, 
                     field2: np.ndarray, 
                     blend_factor: float = 0.5) -> np.ndarray:
        """
        线性混合两个场
        
        Args:
            field1: 第一个场
            field2: 第二个场
            blend_factor: 混合因子 (0=field1, 1=field2)
            
        Returns:
            混合后的场
        """
        return (1 - blend_factor) * field1 + blend_factor * field2
    
    @staticmethod
    def smooth_blend(field1: np.ndarray,
                     field2: np.ndarray,
                     blend_mask: np.ndarray) -> np.ndarray:
        """
        使用蒙版平滑混合
        
        Args:
            field1: 第一个场
            field2: 第二个场
            blend_mask: 混合蒙版 (0=field1, 1=field2)
            
        Returns:
            混合后的场
        """
        # 使用smoothstep
        t = np.clip(blend_mask, 0, 1)
        t = t * t * (3 - 2 * t)
        
        return (1 - t) * field1 + t * field2
    
    @staticmethod
    def attractor_field(x: np.ndarray, y: np.ndarray, z: np.ndarray,
                        attractor_points: List[Tuple[float, float, float]],
                        influence_radius: float = 1.0) -> np.ndarray:
        """
        吸引子场
        
        在指定点附近产生高值区域
        
        Args:
            x, y, z: 坐标网格
            attractor_points: 吸引子位置列表
            influence_radius: 影响半径
            
        Returns:
            吸引子场
        """
        field = np.zeros_like(x)
        
        for ax, ay, az in attractor_points:
            dist = np.sqrt((x - ax)**2 + (y - ay)**2 + (z - az)**2)
            influence = np.exp(-dist**2 / (2 * influence_radius**2))
            field = np.maximum(field, influence)
        
        return field
    
    @staticmethod
    def annulus_field(x: np.ndarray, y: np.ndarray, z: np.ndarray,
                      center: Tuple[float, float, float] = (0, 0, 0),
                      inner_radius: float = 0.3,
                      outer_radius: float = 0.7) -> np.ndarray:
        """
        环形场
        
        在两个半径之间产生高值区域
        
        Args:
            x, y, z: 坐标网格
            center: 环中心
            inner_radius: 内半径
            outer_radius: 外半径
            
        Returns:
            环形场
        """
        cx, cy, cz = center
        r = np.sqrt((x - cx)**2 + (y - cy)**2 + (z - cz)**2)
        
        # 创建环形场
        field = np.ones_like(r)
        field[r < inner_radius] = 0
        field[r > outer_radius] = 0
        
        # 平滑过渡
        transition = (outer_radius - inner_radius) * 0.1
        inner_mask = (r >= inner_radius) & (r < inner_radius + transition)
        outer_mask = (r <= outer_radius) & (r > outer_radius - transition)
        
        if transition > 0:
            field[inner_mask] = (r[inner_mask] - inner_radius) / transition
            field[outer_mask] = (outer_radius - r[outer_mask]) / transition
        
        return field


class CoordinateTransform:
    """
    坐标变换
    
    实现各种坐标系统和变换
    """
    
    @staticmethod
    def cartesian_to_cylindrical(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        笛卡尔坐标 -> 圆柱坐标
        
        Returns:
            (rho, theta, z)
        """
        rho = np.sqrt(x**2 + y**2)
        theta = np.arctan2(y, x)
        return rho, theta, z
    
    @staticmethod
    def cylindrical_to_cartesian(rho: np.ndarray, theta: np.ndarray, z: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        圆柱坐标 -> 笛卡尔坐标
        
        Returns:
            (x, y, z)
        """
        x = rho * np.cos(theta)
        y = rho * np.sin(theta)
        return x, y, z
    
    @staticmethod
    def cartesian_to_spherical(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        笛卡尔坐标 -> 球坐标
        
        Returns:
            (r, theta, phi): 半径, 极角, 方位角
        """
        r = np.sqrt(x**2 + y**2 + z**2)
        theta = np.arccos(z / (r + 1e-10))
        phi = np.arctan2(y, x)
        return r, theta, phi
    
    @staticmethod
    def spherical_to_cartesian(r: np.ndarray, theta: np.ndarray, phi: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        球坐标 -> 笛卡尔坐标
        
        Args:
            r: 半径
            theta: 极角 (从z轴)
            phi: 方位角 (在xy平面)
            
        Returns:
            (x, y, z)
        """
        x = r * np.sin(theta) * np.cos(phi)
        y = r * np.sin(theta) * np.sin(phi)
        z = r * np.cos(theta)
        return x, y, z
    
    @staticmethod
    def twist_transform(x: np.ndarray, y: np.ndarray, z: np.ndarray,
                        axis: Tuple[float, float, float] = (0, 0, 1),
                        angle_per_unit: float = np.pi) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        扭曲变换
        
        绕指定轴扭曲空间
        
        Args:
            x, y, z: 输入坐标
            axis: 扭曲轴
            angle_per_unit: 每单位长度的扭转角
            
        Returns:
            变换后的坐标 (x', y', z')
        """
        axis = np.array(axis)
        axis = axis / (np.linalg.norm(axis) + 1e-10)
        
        # 投影到轴上
        projection = x * axis[0] + y * axis[1] + z * axis[2]
        
        # 扭曲角度
        theta = angle_per_unit * projection
        
        # Rodrigues旋转公式
        p = np.stack([x, y, z], axis=-1)
        
        cos_theta = np.cos(theta)
        sin_theta = np.sin(theta)
        
        # p' = p*cos(θ) + (axis × p)*sin(θ) + axis*(axis·p)*(1-cos(θ))
        cross = np.cross(axis, p)
        dot = np.sum(p * axis, axis=-1, keepdims=True)
        
        p_new = (p * cos_theta[..., np.newaxis] + 
                 cross * sin_theta[..., np.newaxis] + 
                 axis * dot * (1 - cos_theta[..., np.newaxis]))
        
        return p_new[..., 0], p_new[..., 1], p_new[..., 2]
    
    @staticmethod
    def bend_transform(x: np.ndarray, y: np.ndarray, z: np.ndarray,
                       bend_radius: float,
                       bend_axis: str = 'z') -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        弯曲变换
        
        将直结构弯曲成弧形
        
        Args:
            x, y, z: 输入坐标
            bend_radius: 弯曲半径
            bend_axis: 弯曲轴
            
        Returns:
            变换后的坐标
        """
        # 沿指定轴弯曲
        if bend_axis == 'z':
            theta = x / bend_radius
            x_new = bend_radius * np.sin(theta)
            z_new = bend_radius * (1 - np.cos(theta)) + z
            y_new = y
        elif bend_axis == 'y':
            theta = x / bend_radius
            x_new = bend_radius * np.sin(theta)
            y_new = bend_radius * (1 - np.cos(theta)) + y
            z_new = z
        else:  # x
            theta = y / bend_radius
            y_new = bend_radius * np.sin(theta)
            x_new = bend_radius * (1 - np.cos(theta)) + x
            z_new = z
        
        return x_new, y_new, z_new
    
    @staticmethod
    def taper_transform(x: np.ndarray, y: np.ndarray, z: np.ndarray,
                        taper_ratio: float = 0.5,
                        taper_axis: str = 'z') -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        锥度变换
        
        沿轴逐渐缩小
        
        Args:
            x, y, z: 输入坐标
            taper_ratio: 锥度比 (末端/始端)
            taper_axis: 锥度轴
            
        Returns:
            变换后的坐标
        """
        if taper_axis == 'z':
            z_min, z_max = z.min(), z.max()
            t = (z - z_min) / (z_max - z_min + 1e-10)
            scale = 1 - (1 - taper_ratio) * t
            x_new = x * scale
            y_new = y * scale
            z_new = z
        elif taper_axis == 'y':
            y_min, y_max = y.min(), y.max()
            t = (y - y_min) / (y_max - y_min + 1e-10)
            scale = 1 - (1 - taper_ratio) * t
            x_new = x * scale
            y_new = y
            z_new = z * scale
        else:  # x
            x_min, x_max = x.min(), x.max()
            t = (x - x_min) / (x_max - x_min + 1e-10)
            scale = 1 - (1 - taper_ratio) * t
            x_new = x
            y_new = y * scale
            z_new = z * scale
        
        return x_new, y_new, z_new
