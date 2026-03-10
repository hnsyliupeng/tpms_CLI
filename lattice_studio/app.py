#!/usr/bin/env python3
"""
Bioinspired Lattice Studio - 主应用程序

集成所有功能的统一接口:
- TPMS生成
- 支撑晶格
- 生物启发结构
- 梯度变换
- 布尔运算
- 模型导出
- 质量验证
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass, asdict
import json
import os
import sys
from pathlib import Path
from datetime import datetime

# 导入核心模块
from .tpms import (
    TPMSEngine, TPMSConfig, TPMS_TYPE,
    create_tpms_gradient_linear,
    create_tpms_gradient_radial,
    create_tpms_gradient_twist
)
from .lattices import (
    StrutLattice, GeometricLattice, LatticeConfig,
    STRUT_TYPE, GEOMETRIC_TYPE
)
from .bioinspired import (
    BioStructure, BioStructureConfig, BIO_STRUCTURE_TYPE,
    get_bio_structure_from_description
)
from .gradient import (
    GradientField, GradientConfig, GRADIENT_TYPE,
    FieldMerger, CoordinateTransform
)
from .boolean import BooleanEngine, CadQueryEngine
from .export import ModelExporter, generate_metadata_json
from .validation import MeshValidator, ValidationResult


@dataclass
class LatticeModelConfig:
    """晶格模型配置"""
    name: str = "LatticeModel"
    structure_type: str = "TPMS"
    output_dir: str = "./output"
    scale: float = 1.0
    min_wall_thickness: float = 0.5  # mm


class LatticeStudio:
    """
    生物启发式晶格工作室
    
    主控制器类，整合所有功能模块
    """
    
    def __init__(self, config: Optional[LatticeModelConfig] = None):
        self.config = config or LatticeModelConfig()
        
        # 初始化模块
        self.tpms_engine = None
        self.strut_lattice = None
        self.geo_lattice = None
        self.bio_structure = None
        self.gradient_field = None
        self.boolean_engine = BooleanEngine()
        self.validator = MeshValidator()
        
        # 当前网格数据
        self._current_mesh: Optional[Dict] = None
        self._metadata: Dict = {}
    
    # ==================== TPMS ====================
    
    def create_tpms(self,
                    surface_type: str = "gyroid",
                    cell_size: float = 1.0,
                    repeat_cell: int = 2,
                    resolution: int = 40,
                    offset: float = 0.5,
                    part: str = "sheet",
                    coordinate_system: str = "cartesian") -> Dict:
        """
        创建TPMS结构
        
        Args:
            surface_type: 表面类型 (gyroid, schwarzP, schwarzD, neovius等)
            cell_size: 单元尺寸
            repeat_cell: 重复次数
            resolution: 分辨率
            offset: 偏移/厚度
            part: 部分 (sheet, upper_skeletal, lower_skeletal)
            coordinate_system: 坐标系 (cartesian, cylindrical, spherical)
            
        Returns:
            生成的网格数据
        """
        # 转换类型
        surface_enum = TPMS_TYPE(surface_type)
        
        # 创建配置
        config = TPMSConfig(
            surface_type=surface_enum,
            cell_size=cell_size,
            repeat_cell=repeat_cell,
            resolution=resolution,
            offset=offset,
            part=part,
            coordinate_system=coordinate_system
        )
        
        # 生成
        self.tpms_engine = TPMSEngine(config)
        mesh = self.tpms_engine.generate_mesh()
        
        self._current_mesh = mesh
        self._metadata = self.tpms_engine.get_metadata()
        
        return mesh
    
    def create_tpms_with_gradient(self,
                                  surface_type: str = "gyroid",
                                  gradient_type: str = "linear",
                                  min_offset: float = 0.1,
                                  max_offset: float = 1.0,
                                  **kwargs) -> Dict:
        """
        创建带梯度的TPMS结构
        
        Args:
            surface_type: 表面类型
            gradient_type: 梯度类型 (linear, radial, spherical)
            min_offset: 最小偏移
            max_offset: 最大偏移
            **kwargs: 其他TPMS参数
            
        Returns:
            网格数据
        """
        # 创建TPMS引擎
        surface_enum = TPMS_TYPE(surface_type)
        config = TPMSConfig(
            surface_type=surface_enum,
            cell_size=kwargs.get('cell_size', 1.0),
            repeat_cell=kwargs.get('repeat_cell', 2),
            resolution=kwargs.get('resolution', 40),
            part=kwargs.get('part', 'sheet')
        )
        
        self.tpms_engine = TPMSEngine(config)
        
        # 创建梯度函数
        if gradient_type == "linear":
            gradient_func = create_tpms_gradient_linear(
                axis=kwargs.get('gradient_axis', 'z'),
                min_offset=min_offset,
                max_offset=max_offset
            )
        elif gradient_type == "radial":
            gradient_func = create_tpms_gradient_radial(
                center=kwargs.get('gradient_center', (0, 0, 0)),
                min_offset=min_offset,
                max_offset=max_offset
            )
        else:
            gradient_func = None
        
        # 生成
        mesh = self.tpms_engine.generate_mesh(gradient_func=gradient_func)
        
        self._current_mesh = mesh
        self._metadata = self.tpms_engine.get_metadata()
        self._metadata['gradient_type'] = gradient_type
        
        return mesh
    
    # ==================== 支撑晶格 ====================
    
    def create_strut_lattice(self,
                            strut_type: str = "bcc",
                            cell_size: float = 1.0,
                            repeat_cell: int = 3,
                            strut_radius: float = 0.05) -> Dict:
        """
        创建支撑晶格
        
        Args:
            strut_type: 晶格类型 (bcc, fcc, octet, simple_cubic)
            cell_size: 单元尺寸
            repeat_cell: 重复次数
            strut_radius: 支柱半径
            
        Returns:
            网格数据
        """
        config = LatticeConfig(
            cell_size=cell_size,
            repeat_cell=repeat_cell,
            strut_radius=strut_radius
        )
        
        self.strut_lattice = StrutLattice(config)
        nodes, struts = self.strut_lattice.generate(STRUT_TYPE(strut_type))
        
        mesh = self.strut_lattice.get_mesh(nodes, struts)
        
        self._current_mesh = mesh
        self._metadata = self.strut_lattice.get_metadata(STRUT_TYPE(strut_type))
        
        return mesh
    
    # ==================== 几何晶格 ====================
    
    def create_geometric_lattice(self,
                                 geo_type: str = "icosahedral",
                                 cell_size: float = 1.0) -> Dict:
        """
        创建几何晶格
        
        Args:
            geo_type: 几何类型 (icosahedral, tetrahedral, octahedral等)
            cell_size: 单元尺寸
            
        Returns:
            几何数据
        """
        config = LatticeConfig(cell_size=cell_size)
        
        self.geo_lattice = GeometricLattice(config)
        mesh = self.geo_lattice.generate(GEOMETRIC_TYPE(geo_type))
        
        self._current_mesh = mesh
        self._metadata = self.geo_lattice.get_metadata(GEOMETRIC_TYPE(geo_type))
        
        return mesh
    
    # ==================== 生物结构 ====================
    
    def create_bio_structure(self,
                            structure_type: str = "cellular_trabecular",
                            scale: float = 1.0,
                            resolution: int = 30,
                            **kwargs) -> Dict:
        """
        创建生物启发结构
        
        Args:
            structure_type: 结构类型
            scale: 尺寸
            resolution: 分辨率
            **kwargs: 结构特定参数
            
        Returns:
            网格数据
        """
        config = BioStructureConfig(
            structure_type=BIO_STRUCTURE_TYPE(structure_type),
            scale=scale,
            resolution=resolution,
            # 应用额外参数
            **{k: v for k, v in kwargs.items() 
               if hasattr(BioStructureConfig, k)}
        )
        
        self.bio_structure = BioStructure(config)
        mesh = self.bio_structure.generate()
        
        self._current_mesh = mesh
        self._metadata = self.bio_structure.get_metadata()
        
        return mesh
    
    def create_bio_structure_from_text(self, 
                                       description: str,
                                       **kwargs) -> Dict:
        """
        从自然语言描述创建生物结构
        
        Args:
            description: 描述文本
            **kwargs: 其他参数
            
        Returns:
            网格数据
        """
        # 推断结构类型
        structure_type = get_bio_structure_from_description(description)
        
        if structure_type is None:
            # 默认使用骨小梁结构
            structure_type = BIO_STRUCTURE_TYPE.CELLULAR_TRABECULAR
        
        return self.create_bio_structure(
            structure_type=structure_type.value,
            **kwargs
        )
    
    # ==================== 布尔运算 ====================
    
    def boolean_union(self, mesh1: Dict, mesh2: Dict) -> Dict:
        """布尔并集"""
        return self.boolean_engine.boolean_union(mesh1, mesh2)
    
    def boolean_intersection(self, mesh1: Dict, mesh2: Dict) -> Dict:
        """布尔交集"""
        return self.boolean_engine.boolean_intersection(mesh1, mesh2)
    
    def boolean_difference(self, mesh1: Dict, mesh2: Dict) -> Dict:
        """布尔差集"""
        return self.boolean_engine.boolean_difference(mesh1, mesh2)
    
    def clip_to_boundary(self, lattice_mesh: Dict, boundary_mesh: Dict) -> Dict:
        """将晶格裁剪到边界"""
        return self.boolean_engine.lattice_in_boundary(lattice_mesh, boundary_mesh)
    
    # ==================== 验证 ====================
    
    def validate(self, check_self_intersection: bool = True) -> ValidationResult:
        """
        验证当前网格
        
        Returns:
            验证结果
        """
        if self._current_mesh is None:
            raise ValueError("No mesh to validate. Create a model first.")
        
        return self.validator.validate(
            self._current_mesh,
            check_self_intersection=check_self_intersection
        )
    
    def repair(self) -> Dict:
        """
        尝试修复当前网格
        
        Returns:
            修复后的网格
        """
        if self._current_mesh is None:
            raise ValueError("No mesh to repair. Create a model first.")
        
        self._current_mesh = self.validator.repair_mesh(self._current_mesh)
        return self._current_mesh
    
    # ==================== 导出 ====================
    
    def export(self, 
               filename: str,
               format: str = "stl",
               include_metadata: bool = True) -> bool:
        """
        导出当前模型
        
        Args:
            filename: 文件名（不含扩展名）
            format: 格式 (stl, obj, json, vtk)
            include_metadata: 是否包含元数据
            
        Returns:
            是否成功
        """
        if self._current_mesh is None:
            raise ValueError("No mesh to export. Create a model first.")
        
        # 创建输出目录
        output_dir = Path(self.config.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        success = False
        
        if format.lower() == "stl":
            filepath = output_dir / f"{filename}.stl"
            success = ModelExporter.export_stl(
                self._current_mesh,
                str(filepath),
                binary=True
            )
        elif format.lower() == "obj":
            filepath = output_dir / f"{filename}.obj"
            success = ModelExporter.export_obj(
                self._current_mesh,
                str(filepath)
            )
        elif format.lower() == "json":
            filepath = output_dir / f"{filename}.json"
            success = ModelExporter.export_json(
                self._current_mesh,
                str(filepath),
                metadata=self._metadata if include_metadata else None
            )
        elif format.lower() == "vtk":
            filepath = output_dir / f"{filename}.vtk"
            success = ModelExporter.export_vtk(
                self._current_mesh,
                str(filepath)
            )
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        # 生成元数据文件
        if include_metadata and success:
            meta_path = output_dir / f"{filename}_metadata.json"
            generate_metadata_json(
                str(meta_path),
                {
                    'filename': f"{filename}.{format}",
                    'num_vertices': len(self._current_mesh.get('vertices', [])),
                    'num_faces': len(self._current_mesh.get('faces', [])),
                },
                structure_type=self._metadata.get('type', 'unknown'),
                gradient_type=self._metadata.get('gradient_type', 'none'),
                bio_inspiration=self._metadata.get('structure_type', 'none')
            )
        
        return success
    
    def export_all_formats(self, filename: str) -> Dict[str, bool]:
        """
        导出所有支持的格式
        
        Args:
            filename: 基础文件名
            
        Returns:
            各格式的导出状态
        """
        results = {}
        
        for fmt in ['stl', 'obj', 'json', 'vtk']:
            try:
                results[fmt] = self.export(filename, format=fmt)
            except Exception as e:
                results[fmt] = False
                print(f"Failed to export {fmt}: {e}")
        
        return results
    
    # ==================== 信息 ====================
    
    def get_info(self) -> Dict:
        """获取当前模型信息"""
        if self._current_mesh is None:
            return {'status': 'No model loaded'}
        
        vertices = self._current_mesh.get('vertices', np.array([]))
        faces = self._current_mesh.get('faces', np.array([]))
        
        return {
            'num_vertices': len(vertices),
            'num_faces': len(faces),
            'metadata': self._metadata,
            'config': asdict(self.config)
        }
    
    @staticmethod
    def list_tpms_types() -> List[str]:
        """列出所有TPMS类型"""
        return [t.value for t in TPMS_TYPE]
    
    @staticmethod
    def list_strut_types() -> List[str]:
        """列出所有支柱晶格类型"""
        return [t.value for t in STRUT_TYPE]
    
    @staticmethod
    def list_bio_structures() -> List[str]:
        """列出所有生物结构类型"""
        return [t.value for t in BIO_STRUCTURE_TYPE]


# ==================== 便捷函数 ====================

def create_gyroid(cell_size: float = 1.0, 
                  repeat: int = 2, 
                  resolution: int = 40,
                  offset: float = 0.5) -> Dict:
    """快速创建Gyroid结构"""
    studio = LatticeStudio()
    return studio.create_tpms(
        surface_type="gyroid",
        cell_size=cell_size,
        repeat_cell=repeat,
        resolution=resolution,
        offset=offset
    )


def create_bone_lattice(scale: float = 1.0,
                        porosity: float = 0.7) -> Dict:
    """快速创建骨骼晶格结构"""
    studio = LatticeStudio()
    return studio.create_bio_structure(
        structure_type="hybrid_bone",
        scale=scale,
        porosity=porosity
    )


def create_nacre_structure(scale: float = 1.0,
                          layers: int = 10) -> Dict:
    """快速创建珍珠层结构"""
    studio = LatticeStudio()
    return studio.create_bio_structure(
        structure_type="layered_nacre",
        scale=scale,
        layer_count=layers
    )


# ==================== 主程序入口 ====================

def main():
    """命令行入口"""
    print("=" * 60)
    print("  Bioinspired Lattice Studio v1.0.0")
    print("  生成生物启发式晶格结构")
    print("=" * 60)
    
    # 创建示例
    studio = LatticeStudio()
    
    print("\n支持的TPMS类型:")
    for t in LatticeStudio.list_tpms_types()[:10]:
        print(f"  - {t}")
    print("  ...")
    
    print("\n支持的支柱晶格类型:")
    for t in LatticeStudio.list_strut_types():
        print(f"  - {t}")
    
    print("\n支持的生物结构类型:")
    for t in LatticeStudio.list_bio_structures()[:8]:
        print(f"  - {t}")
    print("  ...")
    
    # 创建示例模型
    print("\n正在创建示例Gyroid结构...")
    mesh = studio.create_tpms(
        surface_type="gyroid",
        cell_size=1.0,
        repeat_cell=2,
        resolution=30,
        offset=0.5
    )
    
    print(f"生成完成:")
    print(f"  顶点数: {len(mesh['vertices'])}")
    print(f"  面数: {len(mesh['faces'])}")
    
    # 验证
    print("\n验证网格...")
    result = studio.validate(check_self_intersection=False)
    print(f"  有效: {result.is_valid}")
    print(f"  流形: {result.is_manifold}")
    print(f"  水密: {result.is_watertight}")
    
    # 导出
    print("\n导出模型...")
    output_dir = Path("./output_lattices")
    output_dir.mkdir(parents=True, exist_ok=True)
    studio.config.output_dir = str(output_dir)
    
    results = studio.export_all_formats("demo_gyroid")
    for fmt, success in results.items():
        print(f"  {fmt}: {'成功' if success else '失败'}")
    
    print("\n完成!")


if __name__ == "__main__":
    main()
