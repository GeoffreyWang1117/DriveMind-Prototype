#!/usr/bin/env python3
"""
DriveMind 项目状态检查工具
Project Status Check Tool

此脚本用于检查项目的完整性、代码质量和功能状态
"""

import os
import sys
import importlib
import traceback
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import subprocess

class ProjectStatusChecker:
    """项目状态检查器"""
    
    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.results = {
            'modules': {},
            'dependencies': {},
            'files': {},
            'errors': [],
            'warnings': []
        }
    
    def check_all(self) -> Dict:
        """执行完整的项目检查"""
        print("🔍 DriveMind 项目状态检查")
        print("=" * 50)
        
        # 检查核心模块
        self._check_core_modules()
        
        # 检查文件完整性
        self._check_file_integrity()
        
        # 检查依赖项
        self._check_dependencies()
        
        # 生成报告
        self._generate_report()
        
        return self.results
    
    def _check_core_modules(self):
        """检查核心模块状态"""
        print("\n📦 检查核心模块状态")
        print("-" * 30)
        
        core_modules = {
            'decision_evaluation': [
                'baseline_algorithms',
                'evaluation_engine', 
                '__init__'
            ],
            'local_demo': [
                'basic_highd_demo',
                'remote_highd_demo',
                'image_viewer_server'
            ],
            'data_integration': [
                'unified_data_loader',
                'round_processor'
            ],
            'risk_assessment': [
                'traditional_risk'
            ],
            'llm_integration': [
                'llm_reasoner',
                'enhanced_llm_reasoner',
                'corpus_builder'
            ]
        }
        
        for module_name, submodules in core_modules.items():
            module_status = self._check_module(module_name, submodules)
            self.results['modules'][module_name] = module_status
            
            status_icon = "✅" if module_status['status'] == 'OK' else "❌"
            print(f"{status_icon} {module_name}: {module_status['status']}")
            
            if module_status['errors']:
                for error in module_status['errors']:
                    print(f"   ⚠️  {error}")
    
    def _check_module(self, module_name: str, submodules: List[str]) -> Dict:
        """检查单个模块的状态"""
        module_path = self.project_root / module_name
        
        if not module_path.exists():
            return {
                'status': 'MISSING',
                'errors': [f'模块目录不存在: {module_path}'],
                'submodules': {}
            }
        
        # 临时添加到Python路径
        sys.path.insert(0, str(self.project_root))
        
        status = 'OK'
        errors = []
        submodule_status = {}
        
        for submodule in submodules:
            try:
                full_module_name = f"{module_name}.{submodule}"
                module = importlib.import_module(full_module_name)
                submodule_status[submodule] = 'OK'
            except ImportError as e:
                submodule_status[submodule] = f'IMPORT_ERROR: {str(e)}'
                errors.append(f'{submodule}: 导入失败 - {str(e)}')
                status = 'ERROR'
            except Exception as e:
                submodule_status[submodule] = f'ERROR: {str(e)}'
                errors.append(f'{submodule}: 运行时错误 - {str(e)}')
                status = 'ERROR'
        
        # 移除临时路径
        sys.path.remove(str(self.project_root))
        
        return {
            'status': status,
            'errors': errors,
            'submodules': submodule_status
        }
    
    def _check_file_integrity(self):
        """检查文件完整性"""
        print("\n📁 检查文件完整性")
        print("-" * 30)
        
        critical_files = [
            'decision_evaluation/baseline_algorithms.py',
            'decision_evaluation/evaluation_engine.py',
            'decision_evaluation/demo_evaluation.py',
            'local_demo/basic_highd_demo.py',
            'local_demo/remote_highd_demo.py',
            'README_FINAL.md',
            'PROJECT_FEATURE_DOCUMENTATION.md',
            'TECHNICAL_ROADMAP.md'
        ]
        
        for file_path in critical_files:
            full_path = self.project_root / file_path
            if full_path.exists():
                file_size = full_path.stat().st_size
                self.results['files'][file_path] = {
                    'status': 'OK',
                    'size': file_size
                }
                print(f"✅ {file_path} ({file_size} bytes)")
            else:
                self.results['files'][file_path] = {
                    'status': 'MISSING',
                    'size': 0
                }
                print(f"❌ {file_path} (缺失)")
                self.results['errors'].append(f'关键文件缺失: {file_path}')
    
    def _check_dependencies(self):
        """检查依赖项"""
        print("\n📦 检查依赖项")
        print("-" * 30)
        
        required_packages = [
            'numpy',
            'pandas', 
            'matplotlib'
        ]
        
        optional_packages = [
            'seaborn',
            'scipy',
            'scikit-learn'
        ]
        
        for package in required_packages:
            try:
                importlib.import_module(package)
                self.results['dependencies'][package] = 'REQUIRED_OK'
                print(f"✅ {package} (必需)")
            except ImportError:
                self.results['dependencies'][package] = 'REQUIRED_MISSING'
                print(f"❌ {package} (必需，缺失)")
                self.results['errors'].append(f'必需依赖缺失: {package}')
        
        for package in optional_packages:
            try:
                importlib.import_module(package)
                self.results['dependencies'][package] = 'OPTIONAL_OK'
                print(f"✅ {package} (可选)")
            except ImportError:
                self.results['dependencies'][package] = 'OPTIONAL_MISSING'
                print(f"⚠️  {package} (可选，缺失)")
                self.results['warnings'].append(f'可选依赖缺失: {package}')
    
    def _generate_report(self):
        """生成状态报告"""
        print("\n📊 项目状态总结")
        print("=" * 50)
        
        # 模块状态统计
        total_modules = len(self.results['modules'])
        ok_modules = sum(1 for m in self.results['modules'].values() if m['status'] == 'OK')
        
        print(f"📦 模块状态: {ok_modules}/{total_modules} 正常")
        
        # 文件状态统计
        total_files = len(self.results['files'])
        ok_files = sum(1 for f in self.results['files'].values() if f['status'] == 'OK')
        
        print(f"📁 文件完整性: {ok_files}/{total_files} 完整")
        
        # 依赖状态统计
        required_deps = [k for k, v in self.results['dependencies'].items() if 'REQUIRED' in v]
        ok_required = sum(1 for k, v in self.results['dependencies'].items() if v == 'REQUIRED_OK')
        
        print(f"📦 必需依赖: {ok_required}/{len(required_deps)} 满足")
        
        # 错误和警告
        print(f"❌ 错误数量: {len(self.results['errors'])}")
        print(f"⚠️  警告数量: {len(self.results['warnings'])}")
        
        # 总体评估
        if len(self.results['errors']) == 0:
            if len(self.results['warnings']) == 0:
                print("\n🎉 项目状态: 优秀 (无错误，无警告)")
                overall_status = "EXCELLENT"
            else:
                print("\n✅ 项目状态: 良好 (无错误，有警告)")
                overall_status = "GOOD"
        else:
            print(f"\n⚠️  项目状态: 需要修复 ({len(self.results['errors'])}个错误)")
            overall_status = "NEEDS_FIXING"
        
        self.results['overall_status'] = overall_status
        
        # 详细错误列表
        if self.results['errors']:
            print("\n❌ 需要修复的错误:")
            for i, error in enumerate(self.results['errors'], 1):
                print(f"   {i}. {error}")
        
        if self.results['warnings']:
            print("\n⚠️  警告信息:")
            for i, warning in enumerate(self.results['warnings'], 1):
                print(f"   {i}. {warning}")
    
    def run_functional_tests(self):
        """运行功能测试"""
        print("\n🧪 运行功能测试")
        print("-" * 30)
        
        tests = [
            self._test_decision_evaluation,
            self._test_data_loading,
            self._test_visualization
        ]
        
        for test in tests:
            try:
                test()
            except Exception as e:
                print(f"❌ 测试失败: {test.__name__} - {str(e)}")
                self.results['errors'].append(f'功能测试失败: {test.__name__}')
    
    def _test_decision_evaluation(self):
        """测试决策评估功能"""
        sys.path.insert(0, str(self.project_root))
        try:
            from decision_evaluation import BaselineDecisionFactory, ScenarioData
            
            # 创建场景
            scenario_data = ScenarioData()
            scenario_data.generate_synthetic_scenarios(5)
            
            # 创建算法
            algorithms = BaselineDecisionFactory.create_all_baselines()
            
            # 测试决策
            test_scenario = {
                'ego_speed': 50.0,
                'front_distance': 30.0,
                'front_speed': 40.0
            }
            
            for algo in algorithms:
                decision = algo.make_decision(test_scenario)
                assert hasattr(decision, 'action'), f"决策对象缺少action属性: {algo.name}"
                assert hasattr(decision, 'target_speed'), f"决策对象缺少target_speed属性: {algo.name}"
            
            print("✅ 决策评估功能测试通过")
            
        except Exception as e:
            print(f"❌ 决策评估功能测试失败: {str(e)}")
            raise
        finally:
            if str(self.project_root) in sys.path:
                sys.path.remove(str(self.project_root))
    
    def _test_data_loading(self):
        """测试数据加载功能"""
        sys.path.insert(0, str(self.project_root))
        try:
            from data_integration.unified_data_loader import UnifiedDataLoader
            
            loader = UnifiedDataLoader()
            assert hasattr(loader, 'load_dataset'), "UnifiedDataLoader缺少load_dataset方法"
            assert hasattr(loader, 'load_all_datasets'), "UnifiedDataLoader缺少load_all_datasets方法"
            
            print("✅ 数据加载功能测试通过")
            
        except Exception as e:
            print(f"❌ 数据加载功能测试失败: {str(e)}")
            raise
        finally:
            if str(self.project_root) in sys.path:
                sys.path.remove(str(self.project_root))
    
    def _test_visualization(self):
        """测试可视化功能"""
        # 这里只测试导入，不运行GUI
        sys.path.insert(0, str(self.project_root))
        try:
            from local_demo import basic_highd_demo, remote_highd_demo
            
            assert hasattr(basic_highd_demo, 'BasicHighDVisualizer'), "缺少BasicHighDVisualizer类"
            assert hasattr(remote_highd_demo, 'main'), "缺少main函数"
            
            print("✅ 可视化功能测试通过")
            
        except Exception as e:
            print(f"❌ 可视化功能测试失败: {str(e)}")
            raise
        finally:
            if str(self.project_root) in sys.path:
                sys.path.remove(str(self.project_root))

def main():
    """主函数"""
    project_root = "/home/coder-gw/autodrive/DriveMind"
    
    checker = ProjectStatusChecker(project_root)
    
    # 基础检查
    results = checker.check_all()
    
    # 功能测试
    checker.run_functional_tests()
    
    # 保存结果到文件
    import json
    output_file = Path(project_root) / "project_status_report.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 详细报告已保存到: {output_file}")
    
    # 返回状态码
    if results['overall_status'] == 'EXCELLENT':
        return 0
    elif results['overall_status'] == 'GOOD':
        return 0
    else:
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
