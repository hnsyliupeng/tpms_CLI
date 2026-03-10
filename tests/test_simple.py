#!/usr/bin/env python3
"""
简化测试脚本 - 直接测试核心功能
"""

import sys
import os
import json
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, List

import numpy as np

# 添加模块路径
sys.path.insert(0, str(Path(__file__).parent.parent))


def test_tpms():
    """测试TPMS生成"""
    print("\n[1] 测试TPMS生成...")
    
    from lattice_studio.tpms import TPMSEngine, TPMSConfig, TPMS_TYPE
    
    tpms_types = [
        TPMS_TYPE.GYROID,
        TPMS_TYPE.SCHWARZ_P,
        TPMS_TYPE.SCHWARZ_D,
    ]
    
    results = []
    for surface_type in tpms_types:
        try:
            config = TPMSConfig(
                surface_type=surface_type,
                cell_size=1.0,
                repeat_cell=2,
                resolution=25,
                offset=0.5
            )
            engine = TPMSEngine(config)
            mesh = engine.generate_mesh()
            
            result = {
                'type': surface_type.value,
                'vertices': len(mesh['vertices']),
                'faces': len(mesh['faces']),
                'success': len(mesh['vertices']) > 0
            }
            results.append(result)
            print(f"  ✓ {surface_type.value}: {result['vertices']} vertices, {result['faces']} faces")
        except Exception as e:
            print(f"  ✗ {surface_type.value}: {str(e)}")
            results.append({'type': surface_type.value, 'success': False, 'error': str(e)})
    
    return results


def test_strut_lattices():
    """测试支撑晶格"""
    print("\n[2] 测试支撑晶格...")
    
    from lattice_studio.lattices import StrutLattice, LatticeConfig, STRUT_TYPE
    
    strut_types = [STRUT_TYPE.BCC, STRUT_TYPE.FCC, STRUT_TYPE.OCTET]
    
    results = []
    for strut_type in strut_types:
        try:
            config = LatticeConfig(cell_size=1.0, repeat_cell=2, strut_radius=0.05)
            lattice = StrutLattice(config)
            nodes, struts = lattice.generate(strut_type)
            
            result = {
                'type': strut_type.value,
                'nodes': len(nodes),
                'struts': len(struts),
                'success': len(nodes) > 0
            }
            results.append(result)
            print(f"  ✓ {strut_type.value}: {result['nodes']} nodes, {result['struts']} struts")
        except Exception as e:
            print(f"  ✗ {strut_type.value}: {str(e)}")
            results.append({'type': strut_type.value, 'success': False, 'error': str(e)})
    
    return results


def test_bio_structures():
    """测试生物结构"""
    print("\n[3] 测试生物结构...")
    
    from lattice_studio.bioinspired import BioStructure, BioStructureConfig, BIO_STRUCTURE_TYPE
    
    bio_types = [
        BIO_STRUCTURE_TYPE.CELLULAR_TRABECULAR,
        BIO_STRUCTURE_TYPE.LAYERED_NACRE,
        BIO_STRUCTURE_TYPE.HYBRID_BONE,
    ]
    
    results = []
    for bio_type in bio_types:
        try:
            config = BioStructureConfig(
                structure_type=bio_type,
                scale=1.0,
                resolution=20
            )
            structure = BioStructure(config)
            mesh = structure.generate()
            
            result = {
                'type': bio_type.value,
                'vertices': len(mesh.get('vertices', [])),
                'success': len(mesh.get('vertices', [])) > 0
            }
            results.append(result)
            print(f"  ✓ {bio_type.value}: {result['vertices']} vertices")
        except Exception as e:
            print(f"  ✗ {bio_type.value}: {str(e)}")
            results.append({'type': bio_type.value, 'success': False, 'error': str(e)})
    
    return results


def test_validation():
    """测试网格验证"""
    print("\n[4] 测试网格验证...")
    
    from lattice_studio.validation import MeshValidator
    
    # 创建简单立方体网格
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
    
    validator = MeshValidator(verbose=False)
    result = validator.validate(mesh, check_self_intersection=False)
    
    print(f"  立方体验证:")
    print(f"    - 流形: {result.is_manifold}")
    print(f"    - 水密: {result.is_watertight}")
    print(f"    - 有效: {result.is_valid}")
    
    return {'success': result.is_manifold}


def test_export():
    """测试导出功能"""
    print("\n[5] 测试导出功能...")
    
    from lattice_studio.export import ModelExporter
    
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
    
    output_dir = Path("./test_output/exports")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    results = {}
    
    # STL导出
    try:
        filepath = output_dir / "cube.stl"
        success = ModelExporter.export_stl(mesh, str(filepath))
        results['stl'] = success
        print(f"  ✓ STL: {success}")
    except Exception as e:
        results['stl'] = False
        print(f"  ✗ STL: {str(e)}")
    
    # OBJ导出
    try:
        filepath = output_dir / "cube.obj"
        success = ModelExporter.export_obj(mesh, str(filepath))
        results['obj'] = success
        print(f"  ✓ OBJ: {success}")
    except Exception as e:
        results['obj'] = False
        print(f"  ✗ OBJ: {str(e)}")
    
    # JSON导出
    try:
        filepath = output_dir / "cube.json"
        success = ModelExporter.export_json(mesh, str(filepath))
        results['json'] = success
        print(f"  ✓ JSON: {success}")
    except Exception as e:
        results['json'] = False
        print(f"  ✗ JSON: {str(e)}")
    
    return results


def generate_demo_models():
    """生成演示模型"""
    print("\n[6] 生成演示模型...")
    
    from lattice_studio.tpms import TPMSEngine, TPMSConfig, TPMS_TYPE
    from lattice_studio.bioinspired import BioStructure, BioStructureConfig, BIO_STRUCTURE_TYPE
    from lattice_studio.export import ModelExporter
    
    output_dir = Path("./output_lattices")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    models_metadata = []
    
    # 模型配置
    models = [
        {"name": "gyroid_01", "type": "tpms", "surface": "gyroid", "offset": 0.3},
        {"name": "gyroid_02", "type": "tpms", "surface": "gyroid", "offset": 0.6},
        {"name": "schwarzP_01", "type": "tpms", "surface": "schwarzP", "offset": 0.4},
        {"name": "schwarzD_01", "type": "tpms", "surface": "schwarzD", "offset": 0.5},
        {"name": "neovius_01", "type": "tpms", "surface": "neovius", "offset": 0.4},
        {"name": "iwp_01", "type": "tpms", "surface": "schoenIWP", "offset": 0.5},
        {"name": "trabecular_01", "type": "bio", "bio_type": "cellular_trabecular"},
        {"name": "nacre_01", "type": "bio", "bio_type": "layered_nacre"},
        {"name": "bone_01", "type": "bio", "bio_type": "hybrid_bone"},
        {"name": "dna_01", "type": "bio", "bio_type": "helical_dna"},
    ]
    
    for i, model_config in enumerate(models):
        name = model_config["name"]
        print(f"  生成 {i+1}/{len(models)}: {name}")
        
        try:
            if model_config["type"] == "tpms":
                config = TPMSConfig(
                    surface_type=TPMS_TYPE(model_config["surface"]),
                    cell_size=1.0,
                    repeat_cell=2,
                    resolution=25,
                    offset=model_config.get("offset", 0.5)
                )
                engine = TPMSEngine(config)
                mesh = engine.generate_mesh()
                metadata = engine.get_metadata()
                
            elif model_config["type"] == "bio":
                config = BioStructureConfig(
                    structure_type=BIO_STRUCTURE_TYPE(model_config["bio_type"]),
                    scale=1.0,
                    resolution=20
                )
                structure = BioStructure(config)
                mesh = structure.generate()
                metadata = structure.get_metadata()
            
            # 导出
            ModelExporter.export_stl(mesh, str(output_dir / f"{name}.stl"))
            ModelExporter.export_obj(mesh, str(output_dir / f"{name}.obj"))
            ModelExporter.export_json(mesh, str(output_dir / f"{name}.json"))
            
            metadata['name'] = name
            metadata['vertices'] = len(mesh['vertices'])
            metadata['faces'] = len(mesh.get('faces', []))
            models_metadata.append(metadata)
            
            print(f"    ✓ 成功: {len(mesh['vertices'])} vertices")
            
        except Exception as e:
            print(f"    ✗ 失败: {str(e)}")
    
    # 保存总元数据
    metadata_file = output_dir / "metadata.json"
    with open(metadata_file, 'w') as f:
        json.dump({
            'generated_at': datetime.now().isoformat(),
            'total_models': len(models_metadata),
            'models': models_metadata
        }, f, indent=2)
    
    print(f"\n元数据已保存到: {metadata_file}")
    
    return models_metadata


def main():
    """运行所有测试"""
    print("=" * 70)
    print("  BIOMINSPIRED LATTICE STUDIO - 测试套件")
    print("=" * 70)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    start_time = time.time()
    
    all_results = {}
    
    # 运行测试
    all_results['tpms'] = test_tpms()
    all_results['strut_lattices'] = test_strut_lattices()
    all_results['bio_structures'] = test_bio_structures()
    all_results['validation'] = test_validation()
    all_results['export'] = test_export()
    all_results['demo_models'] = generate_demo_models()
    
    end_time = time.time()
    duration = end_time - start_time
    
    # 统计
    print("\n" + "=" * 70)
    print("  测试摘要")
    print("=" * 70)
    print(f"耗时: {duration:.2f} 秒")
    
    total_tests = 0
    passed_tests = 0
    
    for category, results in all_results.items():
        if isinstance(results, list):
            for r in results:
                total_tests += 1
                if r.get('success', False):
                    passed_tests += 1
        elif isinstance(results, dict):
            if 'success' in results:
                total_tests += 1
                if results['success']:
                    passed_tests += 1
            else:
                for v in results.values():
                    total_tests += 1
                    if v:
                        passed_tests += 1
    
    print(f"总测试: {total_tests}")
    print(f"通过: {passed_tests}")
    print(f"失败: {total_tests - passed_tests}")
    
    # 保存结果
    output_dir = Path("./test_output")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    results_file = output_dir / "test_results.json"
    with open(results_file, 'w') as f:
        json.dump({
            'timestamp': datetime.now().isoformat(),
            'duration': duration,
            'total': total_tests,
            'passed': passed_tests,
            'failed': total_tests - passed_tests,
            'results': all_results
        }, f, indent=2, default=str)
    
    print(f"\n测试结果已保存到: {results_file}")
    print("=" * 70)
    
    return passed_tests == total_tests


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
