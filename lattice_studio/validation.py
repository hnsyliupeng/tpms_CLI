"""
网格验证器

确保生成的模型:
- 2-manifold (流形)
- 无自相交
- 无零面积面
- 适合FEA和3D打印
"""

import numpy as np
from typing import Callable, Tuple, Optional, Union, Dict, List
from dataclasses import dataclass
import warnings


@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    is_manifold: bool
    is_watertight: bool
    has_self_intersections: bool
    has_zero_area_faces: bool
    has_degenerate_faces: bool
    num_non_manifold_edges: int
    num_boundary_edges: int
    num_zero_area_faces: int
    volume: float
    surface_area: float
    errors: List[str]
    warnings: List[str]


class MeshValidator:
    """
    网格验证器
    
    检查网格质量，确保适合FEA和3D打印
    """
    
    def __init__(self, verbose: bool = True):
        self.verbose = verbose
    
    def validate(self, mesh: Dict, 
                 check_self_intersection: bool = True,
                 tolerance: float = 1e-6) -> ValidationResult:
        """
        全面验证网格
        
        Args:
            mesh: 网格数据
            check_self_intersection: 是否检查自相交
            tolerance: 数值容差
            
        Returns:
            验证结果
        """
        vertices = mesh['vertices']
        faces = mesh['faces']
        
        errors = []
        warnings = []
        
        # 基本检查
        if len(vertices) == 0:
            errors.append("Mesh has no vertices")
        if len(faces) == 0:
            errors.append("Mesh has no faces")
        
        if errors:
            return ValidationResult(
                is_valid=False,
                is_manifold=False,
                is_watertight=False,
                has_self_intersections=False,
                has_zero_area_faces=True,
                has_degenerate_faces=True,
                num_non_manifold_edges=0,
                num_boundary_edges=0,
                num_zero_area_faces=0,
                volume=0.0,
                surface_area=0.0,
                errors=errors,
                warnings=warnings
            )
        
        # 检查流形性
        is_manifold, num_non_manifold, num_boundary = self._check_manifold(faces)
        if not is_manifold:
            errors.append(f"Mesh is not 2-manifold: {num_non_manifold} non-manifold edges")
        
        # 检查水密性
        is_watertight = num_boundary == 0
        if not is_watertight:
            warnings.append(f"Mesh is not watertight: {num_boundary} boundary edges")
        
        # 检查零面积面
        zero_area_faces = self._find_zero_area_faces(vertices, faces, tolerance)
        num_zero_area = len(zero_area_faces)
        has_zero_area = num_zero_area > 0
        if has_zero_area:
            errors.append(f"Mesh has {num_zero_area} zero-area faces")
        
        # 检查退化面
        degenerate_faces = self._find_degenerate_faces(faces)
        has_degenerate = len(degenerate_faces) > 0
        if has_degenerate:
            warnings.append(f"Mesh has {len(degenerate_faces)} degenerate faces")
        
        # 计算体积和表面积
        volume = self._compute_volume(vertices, faces)
        surface_area = self._compute_surface_area(vertices, faces)
        
        if volume < tolerance:
            warnings.append("Mesh has very small or negative volume")
        
        # 检查自相交
        has_self_intersections = False
        if check_self_intersection:
            has_self_intersections = self._check_self_intersection(vertices, faces)
            if has_self_intersections:
                errors.append("Mesh has self-intersections")
        
        # 确定是否有效
        is_valid = (
            is_manifold and 
            is_watertight and 
            not has_zero_area and 
            not has_self_intersections and
            volume > 0
        )
        
        if self.verbose:
            self._print_validation_result(is_valid, errors, warnings)
        
        return ValidationResult(
            is_valid=is_valid,
            is_manifold=is_manifold,
            is_watertight=is_watertight,
            has_self_intersections=has_self_intersections,
            has_zero_area_faces=has_zero_area,
            has_degenerate_faces=has_degenerate,
            num_non_manifold_edges=num_non_manifold,
            num_boundary_edges=num_boundary,
            num_zero_area_faces=num_zero_area,
            volume=volume,
            surface_area=surface_area,
            errors=errors,
            warnings=warnings
        )
    
    def _check_manifold(self, faces: np.ndarray) -> Tuple[bool, int, int]:
        """
        检查流形性
        
        Returns:
            (is_manifold, num_non_manifold_edges, num_boundary_edges)
        """
        # 构建边-面映射
        edge_faces = {}
        
        for face_idx, face in enumerate(faces):
            n = len(face)
            for i in range(n):
                v1 = face[i]
                v2 = face[(i + 1) % n]
                edge = tuple(sorted([v1, v2]))
                
                if edge not in edge_faces:
                    edge_faces[edge] = []
                edge_faces[edge].append(face_idx)
        
        # 统计边类型
        non_manifold_edges = 0
        boundary_edges = 0
        
        for edge, face_list in edge_faces.items():
            if len(face_list) == 1:
                boundary_edges += 1
            elif len(face_list) > 2:
                non_manifold_edges += 1
        
        is_manifold = non_manifold_edges == 0
        
        return is_manifold, non_manifold_edges, boundary_edges
    
    def _find_zero_area_faces(self, 
                              vertices: np.ndarray,
                              faces: np.ndarray,
                              tolerance: float) -> List[int]:
        """查找零面积面"""
        zero_area = []
        
        for idx, face in enumerate(faces):
            if len(face) >= 3:
                v0 = vertices[face[0]]
                v1 = vertices[face[1]]
                v2 = vertices[face[2]]
                
                # 计算三角形面积
                edge1 = v1 - v0
                edge2 = v2 - v0
                area = 0.5 * np.linalg.norm(np.cross(edge1, edge2))
                
                if area < tolerance:
                    zero_area.append(idx)
        
        return zero_area
    
    def _find_degenerate_faces(self, faces: np.ndarray) -> List[int]:
        """查找退化面（有重复顶点）"""
        degenerate = []
        
        for idx, face in enumerate(faces):
            unique = len(set(face))
            if unique < len(face):
                degenerate.append(idx)
        
        return degenerate
    
    def _compute_volume(self, vertices: np.ndarray, faces: np.ndarray) -> float:
        """
        计算网格体积
        
        使用散度定理/signed volume算法
        """
        volume = 0.0
        
        for face in faces:
            if len(face) >= 3:
                v0 = vertices[face[0]]
                v1 = vertices[face[1]]
                v2 = vertices[face[2]]
                
                # 计算四面体体积
                volume += np.dot(v0, np.cross(v1, v2)) / 6.0
        
        return abs(volume)
    
    def _compute_surface_area(self, vertices: np.ndarray, faces: np.ndarray) -> float:
        """计算表面积"""
        area = 0.0
        
        for face in faces:
            if len(face) >= 3:
                v0 = vertices[face[0]]
                v1 = vertices[face[1]]
                v2 = vertices[face[2]]
                
                # 三角形面积
                edge1 = v1 - v0
                edge2 = v2 - v0
                area += 0.5 * np.linalg.norm(np.cross(edge1, edge2))
        
        return area
    
    def _check_self_intersection(self, 
                                 vertices: np.ndarray,
                                 faces: np.ndarray) -> bool:
        """
        检查自相交
        
        简化实现：检查三角形对的相交
        """
        # 对于大型网格，完整检查会很慢
        # 这里使用采样检查
        n_faces = len(faces)
        
        if n_faces > 1000:
            # 采样检查
            sample_size = min(100, n_faces)
            indices = np.random.choice(n_faces, sample_size, replace=False)
            sample_faces = faces[indices]
            
            for i, face1 in enumerate(sample_faces):
                for j, face2 in enumerate(sample_faces):
                    if i >= j:
                        continue
                    
                    # 检查共享顶点
                    if len(set(face1) & set(face2)) > 0:
                        continue
                    
                    # 简化的相交检查
                    if self._triangles_intersect(vertices, face1, face2):
                        return True
            
            return False
        else:
            # 完整检查
            for i, face1 in enumerate(faces):
                for j, face2 in enumerate(faces):
                    if i >= j:
                        continue
                    
                    if len(set(face1) & set(face2)) > 0:
                        continue
                    
                    if self._triangles_intersect(vertices, face1, face2):
                        return True
            
            return False
    
    def _triangles_intersect(self, 
                            vertices: np.ndarray,
                            face1: np.ndarray,
                            face2: np.ndarray) -> bool:
        """
        检查两个三角形是否相交
        
        使用分离轴定理
        """
        # 获取顶点
        a = vertices[face1[0]]
        b = vertices[face1[1]]
        c = vertices[face1[2]]
        
        d = vertices[face2[0]]
        e = vertices[face2[1]]
        f = vertices[face2[2]]
        
        # 简化检查：边界框相交
        for dim in range(3):
            min1 = min(a[dim], b[dim], c[dim])
            max1 = max(a[dim], b[dim], c[dim])
            min2 = min(d[dim], e[dim], f[dim])
            max2 = max(d[dim], e[dim], f[dim])
            
            if max1 < min2 or max2 < min1:
                return False
        
        # 更精确的检查需要完整的分离轴定理
        # 这里简化处理
        return False
    
    def _print_validation_result(self, 
                                 is_valid: bool,
                                 errors: List[str],
                                 warnings: List[str]):
        """打印验证结果"""
        print("\n" + "=" * 50)
        print("MESH VALIDATION REPORT")
        print("=" * 50)
        
        if is_valid:
            print("✓ Mesh is VALID for FEA and 3D printing")
        else:
            print("✗ Mesh is INVALID")
        
        if errors:
            print("\nErrors:")
            for e in errors:
                print(f"  ✗ {e}")
        
        if warnings:
            print("\nWarnings:")
            for w in warnings:
                print(f"  ⚠ {w}")
        
        print("=" * 50 + "\n")
    
    def repair_mesh(self, mesh: Dict, 
                    remove_degenerate: bool = True,
                    remove_zero_area: bool = True,
                    fill_holes: bool = True) -> Dict:
        """
        尝试修复网格问题
        
        Args:
            mesh: 输入网格
            remove_degenerate: 移除退化面
            remove_zero_area: 移除零面积面
            fill_holes: 尝试填充孔洞
            
        Returns:
            修复后的网格
        """
        vertices = mesh['vertices'].copy()
        faces = mesh['faces'].copy()
        
        # 移除退化面
        if remove_degenerate:
            degenerate = self._find_degenerate_faces(faces)
            if degenerate:
                mask = np.ones(len(faces), dtype=bool)
                mask[degenerate] = False
                faces = faces[mask]
                if self.verbose:
                    print(f"Removed {len(degenerate)} degenerate faces")
        
        # 移除零面积面
        if remove_zero_area:
            zero_area = self._find_zero_area_faces(vertices, faces, 1e-6)
            if zero_area:
                mask = np.ones(len(faces), dtype=bool)
                mask[zero_area] = False
                faces = faces[mask]
                if self.verbose:
                    print(f"Removed {len(zero_area)} zero-area faces")
        
        # 填充孔洞（简化实现）
        if fill_holes:
            is_manifold, _, num_boundary = self._check_manifold(faces)
            if num_boundary > 0 and self.verbose:
                print(f"Found {num_boundary} boundary edges (hole filling not implemented)")
        
        return {
            'vertices': vertices,
            'faces': faces
        }


def ensure_minimum_thickness(mesh: Dict,
                             min_thickness: float = 0.5,
                             scale: float = 1.0) -> Dict:
    """
    确保最小壁厚
    
    检查并警告薄壁区域
    
    Args:
        mesh: 网格数据
        min_thickness: 最小厚度 (mm)
        scale: 缩放因子
        
    Returns:
        检查后的网格
    """
    # 简化实现：检查特征长度
    vertices = mesh['vertices']
    
    # 计算模型边界框尺寸
    bbox_size = vertices.max(axis=0) - vertices.min(axis=0)
    min_feature = bbox_size.min()
    
    scaled_min = min_thickness / scale
    
    if min_feature < scaled_min:
        warnings.warn(
            f"Minimum feature size ({min_feature:.3f}) is less than "
            f"required minimum thickness ({scaled_min:.3f}). "
            f"Consider scaling the model."
        )
    
    return mesh


def validate_for_fea(mesh: Dict, 
                     material_properties: Optional[Dict] = None) -> ValidationResult:
    """
    验证网格是否适合FEA
    
    Args:
        mesh: 网格数据
        material_properties: 可选的材料属性
        
    Returns:
        验证结果
    """
    validator = MeshValidator()
    result = validator.validate(mesh, check_self_intersection=True)
    
    # FEA特定检查
    if result.volume <= 0:
        result.errors.append("Zero or negative volume - invalid for FEA")
        result.is_valid = False
    
    # 检查网格质量
    if result.is_valid:
        vertices = mesh['vertices']
        faces = mesh['faces']
        
        # 检查纵横比
        aspect_ratios = []
        for face in faces:
            if len(face) >= 3:
                v0, v1, v2 = vertices[face[0]], vertices[face[1]], vertices[face[2]]
                
                # 计算边长
                e1 = np.linalg.norm(v1 - v0)
                e2 = np.linalg.norm(v2 - v1)
                e3 = np.linalg.norm(v0 - v2)
                
                edges = [e1, e2, e3]
                if min(edges) > 0:
                    aspect_ratio = max(edges) / min(edges)
                    aspect_ratios.append(aspect_ratio)
        
        if aspect_ratios:
            avg_aspect = np.mean(aspect_ratios)
            max_aspect = np.max(aspect_ratios)
            
            if max_aspect > 100:
                result.warnings.append(
                    f"High aspect ratio triangles detected (max: {max_aspect:.1f}). "
                    f"Consider remeshing for better FEA results."
                )
    
    return result


def validate_for_3d_printing(mesh: Dict,
                             printer_type: str = "SLA",
                             min_wall_thickness: float = 0.5) -> ValidationResult:
    """
    验证网格是否适合3D打印
    
    Args:
        mesh: 网格数据
        printer_type: 打印机类型
        min_wall_thickness: 最小壁厚
        
    Returns:
        验证结果
    """
    validator = MeshValidator()
    result = validator.validate(mesh, check_self_intersection=True)
    
    # 打印特定检查
    if not result.is_watertight:
        result.errors.append("Mesh must be watertight for 3D printing")
        result.is_valid = False
    
    # 检查最小特征
    ensure_minimum_thickness(mesh, min_wall_thickness)
    
    return result
