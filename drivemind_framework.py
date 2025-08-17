"""
DriveMind主框架 - 集成所有模块
DriveMind Main Framework - Integration of All Modules

知识增强的自动驾驶决策框架
"""

import asyncio
import json
from pathlib import Path
from typing import Dict, List, Optional, Union, Tuple
from datetime import datetime
import pandas as pd
import numpy as np

# 导入自定义模块
from data_integration.unified_data_loader import UnifiedDataLoader
from data_integration.ind_processor import InDProcessor
from data_integration.round_processor import RounDProcessor
from risk_assessment.traditional_risk import TraditionalRiskAssessment
from llm_integration.corpus_builder import CorpusBuilder
from llm_integration.llm_reasoner import LLMReasoner

class DriveMindFramework:
    """
    DriveMind主框架类
    
    功能：
    1. 多数据集统一管理
    2. 传统风险评估与LLM推理融合
    3. 知识增强的上下文决策
    4. 安全验证与决策执行
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        初始化DriveMind框架
        
        Args:
            config: 配置字典
        """
        # 默认配置
        self.config = {
            'data_path': '/home/coder-gw/autodrive',
            'output_path': '/home/coder-gw/autodrive/DriveMind/outputs',
            'llm_model': 'gpt-4',
            'llm_api_key': None,
            'performance_mode': 'balanced',
            'enable_llm': True,
            'safety_threshold': 0.7
        }
        
        if config:
            self.config.update(config)
        
        # 创建输出目录
        self.output_path = Path(self.config['output_path'])
        self.output_path.mkdir(parents=True, exist_ok=True)
        
        # 初始化组件
        self._initialize_components()
        
        # 状态跟踪
        self.loaded_datasets = {}
        self.analysis_history = []
        self.decision_history = []
        
        print("🚗 DriveMind框架初始化完成")
        print(f"   数据路径: {self.config['data_path']}")
        print(f"   输出路径: {self.output_path}")
        print(f"   LLM启用: {'是' if self.config['enable_llm'] else '否'}")
    
    def _initialize_components(self):
        """初始化各个组件"""
        print("🔧 初始化DriveMind组件...")
        
        # 数据加载器
        self.data_loader = UnifiedDataLoader(self.config['data_path'])
        
        # 专用数据处理器
        self.ind_processor = InDProcessor()
        self.round_processor = RounDProcessor()
        
        # 风险评估器
        self.risk_assessor = TraditionalRiskAssessment(
            performance_mode=self.config['performance_mode']
        )
        
        # 语料库构建器
        self.corpus_builder = CorpusBuilder(
            output_path=str(self.output_path / "corpus")
        )
        
        # LLM推理器
        if self.config['enable_llm']:
            self.llm_reasoner = LLMReasoner(
                model_name=self.config['llm_model'],
                api_key=self.config['llm_api_key']
            )
        else:
            self.llm_reasoner = None
        
        print("  ✅ 所有组件初始化完成")
    
    def load_datasets(self, dataset_names: List[str], 
                     max_recordings_per_dataset: int = 3) -> Dict[str, Dict]:
        """
        加载多个数据集
        
        Args:
            dataset_names: 数据集名称列表 ['highd', 'ind', 'round']
            max_recordings_per_dataset: 每个数据集最大加载记录数
            
        Returns:
            加载的数据集字典
        """
        print(f"📚 开始加载数据集: {dataset_names}")
        
        for dataset_name in dataset_names:
            if dataset_name in self.data_loader.available_datasets:
                try:
                    dataset_data = self.data_loader.load_dataset(
                        dataset_name, 
                        max_recordings=max_recordings_per_dataset
                    )
                    self.loaded_datasets[dataset_name] = dataset_data
                    print(f"  ✅ {dataset_name.upper()} 加载成功")
                except Exception as e:
                    print(f"  ❌ {dataset_name.upper()} 加载失败: {e}")
            else:
                print(f"  ⚠️  {dataset_name.upper()} 不可用")
        
        print(f"📊 数据集加载完成，成功加载: {list(self.loaded_datasets.keys())}")
        return self.loaded_datasets
    
    async def analyze_scenario(self, dataset_name: str, 
                              recording_id: Optional[int] = None,
                              frame_range: Optional[Tuple[int, int]] = None) -> Dict:
        """
        分析特定场景
        
        Args:
            dataset_name: 数据集名称
            recording_id: 记录ID（None表示使用所有记录）
            frame_range: 帧范围 (start_frame, end_frame)
            
        Returns:
            场景分析结果
        """
        print(f"🔍 开始分析场景: {dataset_name}")
        
        if dataset_name not in self.loaded_datasets:
            raise ValueError(f"数据集 {dataset_name} 未加载")
        
        # 获取轨迹数据
        tracks_df = self.loaded_datasets[dataset_name]['tracks']
        
        # 应用过滤条件
        if recording_id is not None:
            tracks_df = tracks_df[tracks_df['recording_id'] == recording_id]
        
        if frame_range is not None:
            start_frame, end_frame = frame_range
            tracks_df = tracks_df[
                (tracks_df['frame'] >= start_frame) & 
                (tracks_df['frame'] <= end_frame)
            ]
        
        if tracks_df.empty:
            return {'error': '没有符合条件的数据'}
        
        # 第一步：传统风险评估
        print("  📊 执行传统风险评估...")
        traditional_risk = self.risk_assessor.assess_scenario_risk(
            tracks_df, 
            scenario_type=self._map_dataset_to_scenario(dataset_name)
        )
        
        # 第二步：构建语料库
        print("  📝 构建场景语料...")
        scenarios = self.corpus_builder.extract_scenario_features(
            tracks_df,
            frame_window=frame_range
        )
        
        # 第三步：LLM增强分析
        llm_analysis = None
        if self.config['enable_llm'] and self.llm_reasoner and scenarios:
            print("  🧠 执行LLM增强分析...")
            
            # 选择代表性场景进行LLM分析
            representative_scenario = self._select_representative_scenario(scenarios)
            if representative_scenario:
                try:
                    # 构建LLM输入格式
                    llm_input = self._prepare_llm_input(representative_scenario, dataset_name)
                    
                    # LLM场景分析
                    llm_scenario_analysis = await self.llm_reasoner.analyze_scenario(llm_input)
                    
                    # LLM风险评估
                    llm_risk_assessment = await self.llm_reasoner.assess_risk_with_llm(
                        llm_input, traditional_risk
                    )
                    
                    # LLM决策生成
                    llm_decision = await self.llm_reasoner.make_decision(
                        llm_input, llm_risk_assessment
                    )
                    
                    llm_analysis = {
                        'scenario_analysis': llm_scenario_analysis,
                        'risk_assessment': llm_risk_assessment,
                        'decision': llm_decision
                    }
                    
                except Exception as e:
                    print(f"    ⚠️  LLM分析失败: {e}")
                    llm_analysis = {'error': str(e)}
        
        # 整合分析结果
        analysis_result = {
            'dataset_name': dataset_name,
            'recording_id': recording_id,
            'frame_range': frame_range,
            'data_statistics': {
                'total_vehicles': tracks_df['id'].nunique() if 'id' in tracks_df.columns else tracks_df['trackId'].nunique(),
                'total_frames': len(tracks_df['frame'].unique()),
                'time_span': (tracks_df['frame'].min(), tracks_df['frame'].max())
            },
            'traditional_risk_assessment': traditional_risk,
            'extracted_scenarios': len(scenarios),
            'scenario_samples': scenarios[:3],  # 前3个场景样本
            'llm_analysis': llm_analysis,
            'analysis_timestamp': datetime.now().isoformat()
        }
        
        # 记录分析历史
        self.analysis_history.append(analysis_result)
        
        print(f"  ✅ 场景分析完成")
        return analysis_result
    
    async def make_driving_decision(self, scenario_data: Dict) -> Dict:
        """
        生成驾驶决策
        
        Args:
            scenario_data: 场景数据
            
        Returns:
            决策结果
        """
        print("🎯 开始生成驾驶决策...")
        
        # 风险评估
        risk_assessment = self._extract_risk_assessment(scenario_data)
        
        # 安全检查
        if risk_assessment.get('overall_risk', 0) > self.config['safety_threshold']:
            print(f"  ⚠️  检测到高风险场景 (风险值: {risk_assessment['overall_risk']:.3f})")
        
        # 决策生成
        decision_result = {
            'decision_timestamp': datetime.now().isoformat(),
            'risk_assessment': risk_assessment,
            'traditional_decision': self._generate_traditional_decision(scenario_data, risk_assessment),
            'llm_decision': None,
            'final_decision': None,
            'safety_status': 'safe' if risk_assessment.get('overall_risk', 0) <= self.config['safety_threshold'] else 'caution'
        }
        
        # LLM增强决策
        if self.config['enable_llm'] and self.llm_reasoner:
            try:
                llm_decision = await self.llm_reasoner.make_decision(scenario_data, risk_assessment)
                decision_result['llm_decision'] = llm_decision
                
                # 融合决策
                decision_result['final_decision'] = self._fuse_decisions(
                    decision_result['traditional_decision'],
                    llm_decision
                )
                
            except Exception as e:
                print(f"  ⚠️  LLM决策生成失败: {e}")
                decision_result['final_decision'] = decision_result['traditional_decision']
        else:
            decision_result['final_decision'] = decision_result['traditional_decision']
        
        # 记录决策历史
        self.decision_history.append(decision_result)
        
        print("  ✅ 驾驶决策生成完成")
        return decision_result
    
    def generate_comprehensive_report(self, analysis_results: List[Dict], 
                                    output_filename: Optional[str] = None) -> str:
        """
        生成综合分析报告
        
        Args:
            analysis_results: 分析结果列表
            output_filename: 输出文件名
            
        Returns:
            报告文件路径
        """
        print("📄 生成综合分析报告...")
        
        if output_filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"DriveMind_Report_{timestamp}.md"
        
        report_path = self.output_path / output_filename
        
        # 构建报告内容
        report_lines = []
        report_lines.append("# DriveMind 综合分析报告")
        report_lines.append(f"\n**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append(f"**分析场景数**: {len(analysis_results)}")
        
        # 数据集统计
        dataset_stats = {}
        for result in analysis_results:
            dataset_name = result.get('dataset_name', 'unknown')
            if dataset_name not in dataset_stats:
                dataset_stats[dataset_name] = 0
            dataset_stats[dataset_name] += 1
        
        report_lines.append("\n## 数据集分布")
        for dataset, count in dataset_stats.items():
            report_lines.append(f"- {dataset.upper()}: {count} 个场景")
        
        # 风险分析汇总
        report_lines.append("\n## 风险分析汇总")
        
        risk_levels = {'low': 0, 'medium': 0, 'high': 0}
        total_risk_scores = []
        
        for result in analysis_results:
            traditional_risk = result.get('traditional_risk_assessment', {})
            
            # 统计风险等级
            if 'risk_classification' in traditional_risk:
                level = traditional_risk['risk_classification'].get('overall_level', 'unknown')
                if level in risk_levels:
                    risk_levels[level] += 1
            
            # 收集风险分数
            risk_score = traditional_risk.get('risk_classification', {}).get('overall_risk', 0)
            if risk_score > 0:
                total_risk_scores.append(risk_score)
        
        report_lines.append(f"- 低风险场景: {risk_levels['low']}")
        report_lines.append(f"- 中风险场景: {risk_levels['medium']}")
        report_lines.append(f"- 高风险场景: {risk_levels['high']}")
        
        if total_risk_scores:
            report_lines.append(f"- 平均风险值: {np.mean(total_risk_scores):.3f}")
            report_lines.append(f"- 最大风险值: {np.max(total_risk_scores):.3f}")
        
        # LLM分析统计
        llm_success_count = sum(1 for result in analysis_results 
                               if result.get('llm_analysis') and 'error' not in result['llm_analysis'])
        
        report_lines.append("\n## LLM分析统计")
        report_lines.append(f"- LLM分析成功率: {llm_success_count}/{len(analysis_results)} ({llm_success_count/len(analysis_results)*100:.1f}%)")
        
        # 详细场景分析
        report_lines.append("\n## 详细场景分析")
        
        for i, result in enumerate(analysis_results[:5], 1):  # 只显示前5个场景的详细信息
            report_lines.append(f"\n### 场景 {i}: {result.get('dataset_name', 'unknown').upper()}")
            
            # 基础信息
            stats = result.get('data_statistics', {})
            report_lines.append(f"- 车辆数: {stats.get('total_vehicles', 'N/A')}")
            report_lines.append(f"- 帧数: {stats.get('total_frames', 'N/A')}")
            
            # 风险评估
            traditional_risk = result.get('traditional_risk_assessment', {})
            if 'risk_classification' in traditional_risk:
                classification = traditional_risk['risk_classification']
                report_lines.append(f"- 风险等级: {classification.get('overall_level', 'N/A')}")
                report_lines.append(f"- 风险分数: {classification.get('overall_risk', 0):.3f}")
            
            # LLM分析结果
            llm_analysis = result.get('llm_analysis')
            if llm_analysis and 'error' not in llm_analysis:
                if 'decision' in llm_analysis:
                    decision = llm_analysis['decision']
                    report_lines.append(f"- LLM推荐动作: {decision.get('recommended_action', 'N/A')}")
                    report_lines.append(f"- 决策置信度: {decision.get('confidence', 0):.2f}")
        
        # 写入报告文件
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report_lines))
        
        print(f"  ✅ 报告已生成: {report_path}")
        return str(report_path)
    
    def save_analysis_results(self, filename: Optional[str] = None) -> str:
        """保存分析结果到JSON文件"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"drivemind_analysis_{timestamp}.json"
        
        output_file = self.output_path / filename
        
        save_data = {
            'metadata': {
                'created_at': datetime.now().isoformat(),
                'config': self.config,
                'total_analyses': len(self.analysis_history),
                'total_decisions': len(self.decision_history)
            },
            'analysis_history': self.analysis_history,
            'decision_history': self.decision_history,
            'loaded_datasets': {name: {
                'num_recordings': data.get('num_recordings', 0),
                'num_vehicles': data.get('num_vehicles', 0),
                'statistics': data.get('statistics', {})
            } for name, data in self.loaded_datasets.items()}
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(save_data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 分析结果已保存: {output_file}")
        return str(output_file)
    
    # 辅助方法
    def _map_dataset_to_scenario(self, dataset_name: str) -> str:
        """映射数据集到场景类型"""
        mapping = {
            'highd': 'highway',
            'ind': 'intersection', 
            'round': 'roundabout'
        }
        return mapping.get(dataset_name, 'highway')
    
    def _select_representative_scenario(self, scenarios: List[Dict]) -> Optional[Dict]:
        """选择代表性场景"""
        if not scenarios:
            return None
        
        # 优先选择高风险场景
        high_risk_scenarios = [s for s in scenarios if s.get('risk_level') == 'high']
        if high_risk_scenarios:
            return high_risk_scenarios[0]
        
        # 其次选择中风险场景
        medium_risk_scenarios = [s for s in scenarios if s.get('risk_level') == 'medium']
        if medium_risk_scenarios:
            return medium_risk_scenarios[0]
        
        # 最后选择第一个场景
        return scenarios[0]
    
    def _prepare_llm_input(self, scenario: Dict, dataset_name: str) -> Dict:
        """准备LLM输入格式"""
        return {
            'ego_vehicle': scenario.get('spatial_context', {}),
            'environment': scenario.get('surrounding_analysis', {}),
            'motion_features': scenario.get('motion_features', {}),
            'scenario_type': self._map_dataset_to_scenario(dataset_name),
            'risk_level': scenario.get('risk_level', 'low'),
            'dataset_type': dataset_name
        }
    
    def _extract_risk_assessment(self, scenario_data: Dict) -> Dict:
        """从场景数据提取风险评估"""
        return {
            'overall_risk': scenario_data.get('risk_level_score', 0.3),
            'risk_level': scenario_data.get('risk_level', 'medium'),
            'factors': scenario_data.get('risk_factors', [])
        }
    
    def _generate_traditional_decision(self, scenario_data: Dict, 
                                     risk_assessment: Dict) -> Dict:
        """生成传统决策方法的决策"""
        risk_level = risk_assessment.get('risk_level', 'low')
        
        if risk_level == 'high':
            action = "紧急制动或避让"
            confidence = 0.9
        elif risk_level == 'medium':
            action = "减速并保持警惕"
            confidence = 0.7
        else:
            action = "保持当前状态"
            confidence = 0.8
        
        return {
            'recommended_action': action,
            'confidence': confidence,
            'method': 'traditional_rule_based'
        }
    
    def _fuse_decisions(self, traditional_decision: Dict, 
                       llm_decision: Dict) -> Dict:
        """融合传统决策和LLM决策"""
        # 简单融合策略：如果LLM决策置信度高，使用LLM决策；否则使用传统决策
        llm_confidence = llm_decision.get('confidence', 0.0)
        traditional_confidence = traditional_decision.get('confidence', 0.5)
        
        if llm_confidence > traditional_confidence and llm_decision.get('is_safe', False):
            final_decision = llm_decision.copy()
            final_decision['fusion_method'] = 'llm_preferred'
        else:
            final_decision = traditional_decision.copy()
            final_decision['fusion_method'] = 'traditional_preferred'
        
        final_decision['fusion_details'] = {
            'traditional_confidence': traditional_confidence,
            'llm_confidence': llm_confidence,
            'llm_safety_verified': llm_decision.get('is_safe', False)
        }
        
        return final_decision


def main():
    """示例使用函数"""
    print("🚗 DriveMind框架示例运行...")
    
    # 配置
    config = {
        'performance_mode': 'fast',  # 快速模式用于测试
        'enable_llm': False,  # 禁用LLM以避免API依赖
        'safety_threshold': 0.6
    }
    
    # 初始化框架
    framework = DriveMindFramework(config)
    
    # 加载数据集
    datasets_to_load = []
    if 'highd' in framework.data_loader.available_datasets:
        datasets_to_load.append('highd')
    if 'ind' in framework.data_loader.available_datasets:
        datasets_to_load.append('ind')
    
    if not datasets_to_load:
        print("❌ 没有可用的数据集进行测试")
        return
    
    loaded_datasets = framework.load_datasets(datasets_to_load, max_recordings_per_dataset=1)
    
    # 分析场景
    async def run_analysis():
        analysis_results = []
        
        for dataset_name in loaded_datasets:
            try:
                print(f"\n🔍 分析 {dataset_name.upper()} 数据集...")
                result = await framework.analyze_scenario(
                    dataset_name, 
                    frame_range=(1, 100)  # 分析前100帧
                )
                analysis_results.append(result)
                
            except Exception as e:
                print(f"❌ 分析 {dataset_name} 失败: {e}")
        
        if analysis_results:
            # 生成报告
            report_path = framework.generate_comprehensive_report(analysis_results)
            
            # 保存结果
            results_path = framework.save_analysis_results()
            
            print(f"\n📊 分析完成!")
            print(f"   报告: {report_path}")
            print(f"   数据: {results_path}")
        else:
            print("❌ 没有成功的分析结果")
    
    # 运行分析
    try:
        asyncio.run(run_analysis())
    except Exception as e:
        print(f"❌ 运行失败: {e}")


if __name__ == "__main__":
    main()
