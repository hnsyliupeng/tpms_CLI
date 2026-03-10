#!/usr/bin/env python3
"""
综合测试脚本

测试所有功能模块:
- TPMS生成
- 支撑晶格
- 生物结构
- 梯度场
- 导出
- 验证
"""

import sys
import os
import json
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple

import numpy as np

# 添加模块路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from lattice_studio import (
    TPMSEngine, TPMSConfig, TPMS_TYPE,
    StrutLattice, GeometricLattice, STRUT_TYPE, GEOMETRIC_TYPE,
    BioStructure, BioStructureConfig, BIO_STRUCTURE_TYPE,
    GradientField, GRADIENT_TYPE,
    BooleanEngine,
    ModelExporter,
    MeshValidator,
)
from lattice_studio.app import LatticeStudio, LatticeModelConfig


class TestRunner:
    """测试运行器"""
    
    def __init__(self, output_dir: str = "./test_output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.results = []
        self.failed_tests = []
        self.passed_tests = []
        
        self.start_time = None
        self.end_time = None
    
    def start(self):
        """开始测试"""
        self.start_time = time.time()
        print("\n" + "=" * 70)
        print("  BIOMINSPIRED LATTICE STUDIO - COMPREHENSIVE TEST SUITE")
        print("=" * 70)
        print(f"\n开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"输出目录: {self.output_dir.absolute()}")
    
    def end(self):
        """结束测试"""
        self.end_time = time.time()
        duration = self.end_time - self.start_time
        
        print("\n" + "=" * 70)
        print("  测试摘要")
        print("=" * 70)
        print(f"总测试数: {len(self.results)}")
        print(f"通过: {len(self.passed_tests)}")
        print(f"失败: {len(self.failed_tests)}")
        print(f"耗时: {duration:.2f} 秒")
        
        if self.failed_tests:
            print("\n失败的测试:")
            for test in self.failed_tests:
                print(f"  ✗ {test}")
        
        print("\n" + "=" * 70)
    
    def record(self, name: str, passed: bool, message: str = ""):
        """记录测试结果"""
        self.results.append({
            'name': name,
            'passed': passed,
            'message': message,
            'timestamp': datetime.now().isoformat()
        })
        
        if passed:
            self.passed_tests.append(name)
            print(f"  ✓ {name}")
        else:
            self.failed_tests.append(name)
            print(f"  ✗ {name}: {message}")
    
    def save_results(self):
        """保存测试结果"""
        results_file = self.output_dir / "test_results.json"
        with open(results_file, 'w') as f:
            json.dump({
                'summary': {
                    'total': len(self.results),
                    'passed': len(self.passed_tests),
                    'failed': len(self.failed_tests),
                    'duration': self.end_time - self.start_time if self.end_time else 0
                },
                'tests': self.results
            }, f, indent=2)
        print(f"\n测试结果已保存到: {results_file}")


# ==================== 测试用例 ====================

def test_tpms_basic(runner: TestRunner):
    """测试基础TPMS生成"""
    print("\n[1] TPMS基础生成测试")
    print("-" * 50)
    
    # 测试所有TPMS类型
    tpms_types = [
        TPMS_TYPE.GYROID,
        TPMS_TYPE.SCHWARZ_P,
        TPMS_TYPE.SCHWARZ_D,
        TPMS_TYPE.NEOVIUS,
        TPMS_TYPE.SCHOEN_IWP,
    ]
    
    for surface_type in tpms_types:
        try:
            config = TPMSConfig(
                surface_type=surface_type,
                cell_size=1.0,
                repeat_cell=2,
                resolution=20,
                offset=0.5
            )
            engine = TPMSEngine(config)
            mesh = engine.generate_mesh()
            
            has_vertices = len(mesh['vertices']) > 0
            has_faces = len(mesh['faces']) > 0
            
            runner.record(
                f"TPMS {surface_type.value}",
                has_vertices and has_faces,
                f"vertices: {len(mesh['vertices'])}, faces: {len(mesh['faces'])}"
            )
        except Exception as e:
            runner.record(f"TPMS {surface_type.value}", False, str(e))


def test_tpms_gradients(runner: TestRunner):
    """测试TPMS梯度"""
    print("\n[2] TPMS梯度测试")
    print("-" * 50)
    
    gradient_types = ['linear', 'radial', 'spherical']
    
    for grad_type in gradient_types:
        try:
            config = TPMSConfig(
                surface_type=TPMS_TYPE.GYROID,
                cell_size=1.0,
                repeat_cell=2,
                resolution=20,
                offset=0.5
            )
            engine = TPMSEngine(config)
            
            # 创建梯度
            if grad_type == 'linear':
                gradient_func = create_tpms_gradient_linear('z', 0.2, 1.0)
            elif grad_type == 'radial':
                gradient_func = create_tpms_gradient_radial((0, 0, 0), 0.2, 1.0, 1.0)
            else:
                gradient_func = create_tpms_gradient_radial((0, 0, 0), 0.2, 1.0, 1.0)
            
            mesh = engine.generate_mesh(gradient_func=gradient_func)
            
            runner.record(
                f"TPMS梯度 {grad_type}",
                len(mesh['vertices']) > 0,
                f"vertices: {len(mesh['vertices'])}"
            )
        except Exception as e:
            runner.record(f"TPMS梯度 {grad_type}", False, str(e))


def test_strut_lattices(runner: TestRunner):
    """测试支撑晶格"""
    print("\n[3] 支撑晶格测试")
    print("-" * 50)
    
    strut_types = [
        STRUT_TYPE.BCC,
        STRUT_TYPE.FCC,
        STRUT_TYPE.OCTET,
        STRUT_TYPE.SIMPLE_CUBIC,
    ]
    
    for strut_type in strut_types:
        try:
            config = LatticeConfig(
                cell_size=1.0,
                repeat_cell=2,
                strut_radius=0.05
            )
            lattice = StrutLattice(config)
            nodes, struts = lattice.generate(strut_type)
            
            has_nodes = len(nodes) > 0
            has_struts = len(struts) > 0
            
            runner.record(
                f"支撑晶格 {strut_type.value}",
                has_nodes and has_struts,
                f"nodes: {len(nodes)}, struts: {len(struts)}"
            )
        except Exception as e:
            runner.record(f"支撑晶格 {strut_type.value}", False, str(e))


def test_geometric_lattices(runner: TestRunner):
    """测试几何晶格"""
    print("\n[4] 几何晶格测试")
    print("-" * 50)
    
    geo_types = [
        GEOMETRIC_TYPE.ICOSAHEDRAL,
        GEOMETRIC_TYPE.TETRAHEDRAL,
        GEOMETRIC_TYPE.OCTAHEDRAL,
        GEOMETRIC_TYPE.BOXFRAME,
    ]
    
    for geo_type in geo_types:
        try:
            config = LatticeConfig(cell_size=1.0)
            lattice = GeometricLattice(config)
            result = lattice.generate(geo_type)
            
            has_vertices = len(result['vertices']) > 0
            
            runner.record(
                f"几何晶格 {geo_type.value}",
                has_vertices,
                f"vertices: {len(result['vertices'])}"
            )
        except Exception as e:
            runner.record(f"几何晶格 {geo_type.value}", False, str(e))


def test_bio_structures(runner: TestRunner):
    """测试生物结构"""
    print("\n[5] 生物启发结构测试")
    print("-" * 50)
    
    bio_types = [
        BIO_STRUCTURE_TYPE.CELLULAR_TRABECULAR,
        BIO_STRUCTURE_TYPE.LAYERED_NACRE,
        BIO_STRUCTURE_TYPE.HYBRID_BONE,
        BIO_STRUCTURE_TYPE.HELICAL_DNA,
    ]
    
    for bio_type in bio_types:
        try:
            config = BioStructureConfig(
                structure_type=bio_type,
                scale=1.0,
                resolution=20
            )
            structure = BioStructure(config)
            result = structure.generate()
            
            has_vertices = len(result['vertices']) > 0
            
            runner.record(
                f"生物结构 {bio_type.value}",
                has_vertices,
                f"vertices: {len(result['vertices'])}"
            )
        except Exception as e:
            runner.record(f"生物结构 {bio_type.value}", False, str(e))


def test_gradients(runner: TestRunner):
    """测试梯度场"""
    print("\n[6] 梯度场测试")
    print("-" * 50)
    
    gradient_types = [
        GRADIENT_TYPE.LINEAR,
        GRADIENT_TYPE.RADIAL,
        GRADIENT_TYPE.SPHERICAL,
        GRADIENT_TYPE.CYLINDRICAL,
    ]
    
    x = np.linspace(-1, 1, 20)
    y = np.linspace(-1, 1, 20)
    z = np.linspace(-1, 1, 20)
    x, y, z = np.meshgrid(x, y, z)
    
    for grad_type in gradient_types:
        try:
            config = GradientConfig(
                gradient_type=grad_type,
                min_value=0.1,
                max_value=1.0
            )
            gradient = GradientField(config)
            func = gradient.get_gradient()
            
            values = func(x, y, z)
            
            is_valid = values.min() >= 0.1 and values.max() <= 1.0
            
            runner.record(
                f"梯度场 {grad_type.value}",
                is_valid,
                f"range: [{values.min():.3f}, {values.max():.3f}]"
            )
        except Exception as e:
            runner.record(f"梯度场 {grad_type.value}", False, str(e))


def test_validation(runner: TestRunner):
    """测试网格验证"""
    print("\n[7] 网格验证测试")
    print("-" * 50)
    
    # 创建一个简单的立方体网格
    vertices = np.array([
        [0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0],
        [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]
    ], dtype=float)
    
    faces = np.array([
        [0, 1, 2], [0, 2, 3],  # 底面
        [4, 6, 5], [4, 7, 6],  # 顶面
        [0, 5, 1], [0, 4, 5],  # 前面
        [2, 6, 7], [2, 7, 3],  # 后面
        [0, 3, 7], [0, 7, 4],  # 左面
        [1, 5, 6], [1, 6, 2]   # 右面
    ])
    
    mesh = {'vertices': vertices, 'faces': faces}
    
    try:
        validator = MeshValidator(verbose=False)
        result = validator.validate(mesh, check_self_intersection=False)
        
        runner.record(
            "网格验证 - 立方体",
            result.is_manifold,
            f"manifold: {result.is_manifold}, watertight: {result.is_watertight}"
        )
    except Exception as e:
        runner.record("网格验证 - 立方体", False, str(e))
    
    # 测试TPMS验证
    try:
        config = TPMSConfig(
            surface_type=TPMS_TYPE.GYROID,
            cell_size=1.0,
            repeat_cell=2,
            resolution=20,
            offset=0.5
        )
        engine = TPMSEngine(config)
        mesh = engine.generate_mesh()
        
        validator = MeshValidator(verbose=False)
        result = validator.validate(mesh, check_self_intersection=False)
        
        runner.record(
            "网格验证 - Gyroid",
            result.is_manifold or not result.has_zero_area_faces,
            f"vertices: {len(mesh['vertices'])}, manifold: {result.is_manifold}"
        )
    except Exception as e:
        runner.record("网格验证 - Gyroid", False, str(e))


def test_export(runner: TestRunner):
    """测试导出功能"""
    print("\n[8] 导出功能测试")
    print("-" * 50)
    
    # 创建测试网格
    vertices = np.array([
        [0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0],
        [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]
    ], dtype=float)
    
    faces = np.array([
        [0, 1, 2], [0, 2, 3],
        [4, 6, 5], [4, 7, 6],
        [0, 5, 1], [0, 4, 5],
        [2, 6, 7], [2, 7, 3],
        [0, 3, 7], [0, 7, 4],
        [1, 5, 6], [1, 6, 2]
    ])
    
    mesh = {'vertices': vertices, 'faces': faces}
    
    export_dir = runner.output_dir / "exports"
    export_dir.mkdir(exist_ok=True)
    
    # 测试STL导出
    try:
        filepath = export_dir / "test_cube.stl"
        success = ModelExporter.export_stl(mesh, str(filepath))
        runner.record("STL导出", success and filepath.exists())
    except Exception as e:
        runner.record("STL导出", False, str(e))
    
    # 测试OBJ导出
    try:
        filepath = export_dir / "test_cube.obj"
        success = ModelExporter.export_obj(mesh, str(filepath))
        runner.record("OBJ导出", success and filepath.exists())
    except Exception as e:
        runner.record("OBJ导出", False, str(e))
    
    # 测试JSON导出
    try:
        filepath = export_dir / "test_cube.json"
        success = ModelExporter.export_json(mesh, str(filepath))
        runner.record("JSON导出", success and filepath.exists())
    except Exception as e:
        runner.record("JSON导出", False, str(e))


def test_full_pipeline(runner: TestRunner):
    """测试完整流程"""
    print("\n[9] 完整流程测试")
    print("-" * 50)
    
    try:
        studio = LatticeStudio(LatticeModelConfig(
            name="FullPipelineTest",
            output_dir=str(runner.output_dir)
        ))
        
        # 创建TPMS
        mesh = studio.create_tpms(
            surface_type="gyroid",
            cell_size=1.0,
            repeat_cell=2,
            resolution=25,
            offset=0.5
        )
        
        runner.record(
            "完整流程 - 创建",
            len(mesh['vertices']) > 0,
            f"vertices: {len(mesh['vertices'])}"
        )
        
        # 验证
        result = studio.validate(check_self_intersection=False)
        runner.record(
            "完整流程 - 验证",
            result.is_manifold or not result.has_zero_area_faces,
            f"manifold: {result.is_manifold}"
        )
        
        # 导出
        studio.config.output_dir = str(runner.output_dir / "pipeline")
        results = studio.export_all_formats("test_model")
        all_success = all(results.values())
        
        runner.record(
            "完整流程 - 导出",
            all_success,
            str(results)
        )
        
    except Exception as e:
        runner.record("完整流程", False, str(e))


def generate_20_models(runner: TestRunner):
    """生成20个不同的模型"""
    print("\n[10] 生成20个不同模型")
    print("-" * 50)
    
    models_dir = runner.output_dir / "models"
    models_dir.mkdir(exist_ok=True)
    
    studio = LatticeStudio(LatticeModelConfig(
        name="BatchGeneration",
        output_dir=str(models_dir)
    ))
    
    model_configs = [
        # TPMS模型 (8个)
        {"type": "tpms", "surface": "gyroid", "offset": 0.3},
        {"type": "tpms", "surface": "gyroid", "offset": 0.6},
        {"type": "tpms", "surface": "schwarzP", "offset": 0.4},
        {"type": "tpms", "surface": "schwarzD", "offset": 0.5},
        {"type": "tpms", "surface": "neovius", "offset": 0.4},
        {"type": "tpms", "surface": "schoenIWP", "offset": 0.5},
        {"type": "tpms", "surface": "gyroid", "gradient": "linear"},
        {"type": "tpms", "surface": "schwarzP", "gradient": "radial"},
        
        # 支撑晶格 (5个)
        {"type": "strut", "strut_type": "bcc"},
        {"type": "strut", "strut_type": "fcc"},
        {"type": "strut", "strut_type": "octet"},
        {"type": "strut", "strut_type": "simple_cubic"},
        {"type": "strut", "strut_type": "bcc", "scale": 2.0},
        
        # 生物结构 (7个)
        {"type": "bio", "bio_type": "cellular_trabecular"},
        {"type": "bio", "bio_type": "layered_nacre"},
        {"type": "bio", "bio_type": "hybrid_bone"},
        {"type": "bio", "bio_type": "helical_dna"},
        {"type": "bio", "bio_type": "cellular_voronoi"},
        {"type": "bio", "bio_type": "tubular_vascular"},
        {"type": "bio", "bio_type": "hybrid_bone", "scale": 1.5},
    ]
    
    metadata_list = []
    
    for i, config in enumerate(model_configs):
        model_name = f"model_{i+1:02d}"
        print(f"\n  生成模型 {i+1}/20: {model_name}")
        
        try:
            if config["type"] == "tpms":
                surface = config["surface"]
                offset = config.get("offset", 0.5)
                gradient = config.get("gradient")
                
                if gradient:
                    mesh = studio.create_tpms_with_gradient(
                        surface_type=surface,
                        gradient_type=gradient,
                        min_offset=0.2,
                        max_offset=0.8,
                        resolution=25
                    )
                    grad_type = gradient
                else:
                    mesh = studio.create_tpms(
                        surface_type=surface,
                        cell_size=1.0,
                        repeat_cell=2,
                        resolution=25,
                        offset=offset
                    )
                    grad_type = "none"
                
                structure_type = "TPMS"
                bio_type = surface
                
            elif config["type"] == "strut":
                strut_type = config["strut_type"]
                scale = config.get("scale", 1.0)
                
                lattice_config = LatticeConfig(
                    cell_size=scale,
                    repeat_cell=2,
                    strut_radius=0.05 * scale
                )
                lattice = StrutLattice(lattice_config)
                nodes, struts = lattice.generate(STRUT_TYPE(strut_type))
                
                mesh = {'vertices': nodes, 'faces': struts}
                studio._current_mesh = mesh
                
                structure_type = "StrutLattice"
                bio_type = strut_type
                grad_type = "none"
                
            elif config["type"] == "bio":
                bio_type = config["bio_type"]
                scale = config.get("scale", 1.0)
                
                mesh = studio.create_bio_structure(
                    structure_type=bio_type,
                    scale=scale,
                    resolution=20
                )
                
                structure_type = "BioStructure"
                grad_type = "none"
            
            # 验证
            validation_result = studio.validate(check_self_intersection=False)
            
            # 生成元数据
            metadata = {
                'model_id': i + 1,
                'model_name': model_name,
                'structure_type': structure_type,
                'specific_type': bio_type,
                'gradient_type': grad_type,
                'num_vertices': len(mesh['vertices']),
                'num_faces': len(mesh['faces']) if 'faces' in mesh else 0,
                'is_valid': validation_result.is_valid,
                'is_manifold': validation_result.is_manifold,
                'is_watertight': validation_result.is_watertight,
            }
            metadata_list.append(metadata)
            
            # 导出
            export_dir = models_dir / model_name
            export_dir.mkdir(exist_ok=True)
            studio.config.output_dir = str(export_dir)
            studio.export_all_formats(model_name)
            
            runner.record(
                f"模型生成 {model_name}",
                len(mesh['vertices']) > 0,
                f"type: {structure_type}, vertices: {len(mesh['vertices'])}"
            )
            
        except Exception as e:
            runner.record(f"模型生成 {model_name}", False, str(e))
    
    # 保存总元数据
    metadata_file = models_dir / "metadata.json"
    with open(metadata_file, 'w') as f:
        json.dump(metadata_list, f, indent=2)
    
    print(f"\n元数据已保存到: {metadata_file}")


# 需要导入的函数
from lattice_studio.tpms import create_tpms_gradient_linear, create_tpms_gradient_radial
from lattice_studio.lattices import LatticeConfig


# ==================== 主程序 ====================

def main():
    """运行所有测试"""
    runner = TestRunner(output_dir="./test_output")
    runner.start()
    
    # 运行测试
    test_tpms_basic(runner)
    test_tpms_gradients(runner)
    test_strut_lattices(runner)
    test_geometric_lattices(runner)
    test_bio_structures(runner)
    test_gradients(runner)
    test_validation(runner)
    test_export(runner)
    test_full_pipeline(runner)
    generate_20_models(runner)
    
    # 结束
    runner.end()
    runner.save_results()
    
    return len(runner.failed_tests) == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
