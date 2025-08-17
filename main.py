#!/usr/bin/env python3
"""
DriveMind 项目主入口脚本
DriveMind Project Main Entry Script

快速启动DriveMind框架进行自动驾驶场景分析
"""

import sys
import asyncio
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.append(str(project_root))

from drivemind_framework import DriveMindFramework

def print_banner():
    """打印项目横幅"""
    banner = """
╔══════════════════════════════════════════════════════════════════════════════════╗
║                                                                                  ║
║    ██████╗ ██████╗ ██╗██╗   ██╗███████╗███╗   ███╗██╗███╗   ██╗██████╗          ║
║    ██╔══██╗██╔══██╗██║██║   ██║██╔════╝████╗ ████║██║████╗  ██║██╔══██╗         ║
║    ██║  ██║██████╔╝██║██║   ██║█████╗  ██╔████╔██║██║██╔██╗ ██║██║  ██║         ║
║    ██║  ██║██╔══██╗██║╚██╗ ██╔╝██╔══╝  ██║╚██╔╝██║██║██║╚██╗██║██║  ██║         ║
║    ██████╔╝██║  ██║██║ ╚████╔╝ ███████╗██║ ╚═╝ ██║██║██║ ╚████║██████╔╝         ║
║    ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═══╝  ╚══════╝╚═╝     ╚═╝╚═╝╚═╝  ╚═══╝╚═════╝          ║
║                                                                                  ║
║             Knowledge-enhanced Contextual Decision-making Framework             ║
║                        for Autonomous Driving via LLMs                          ║
║                                                                                  ║
╚══════════════════════════════════════════════════════════════════════════════════╝
    """
    print(banner)

def show_menu():
    """显示主菜单"""
    print("\n" + "="*70)
    print("                        DriveMind 主菜单")
    print("="*70)
    print("1. 快速演示 - 分析所有可用数据集")
    print("2. 数据集分析 - 选择特定数据集分析")
    print("3. 风险评估演示 - 展示风险评估能力")
    print("4. LLM推理演示 - 展示大语言模型推理")
    print("5. 语料库构建 - 构建训练语料库")
    print("6. 生成论文图表 - 用于论文的可视化")
    print("7. 系统状态检查 - 检查所有组件状态")
    print("8. 配置设置 - 修改系统配置")
    print("0. 退出系统")
    print("="*70)

async def quick_demo():
    """快速演示功能"""
    print("\n🚀 启动快速演示...")
    
    # 创建配置
    config = {
        'performance_mode': 'fast',
        'enable_llm': False,  # 演示模式禁用LLM以避免API依赖
        'safety_threshold': 0.6
    }
    
    # 初始化框架
    framework = DriveMindFramework(config)
    
    # 检查可用数据集
    available_datasets = framework.data_loader.available_datasets
    if not available_datasets:
        print("❌ 没有可用的数据集！请检查数据路径配置。")
        return
    
    print(f"📊 检测到可用数据集: {available_datasets}")
    
    # 加载数据集（每个最多2个记录用于演示）
    loaded_datasets = framework.load_datasets(available_datasets, max_recordings_per_dataset=2)
    
    if not loaded_datasets:
        print("❌ 数据集加载失败！")
        return
    
    # 执行分析
    analysis_results = []
    
    for dataset_name in loaded_datasets:
        print(f"\n🔍 分析 {dataset_name.upper()} 数据集...")
        try:
            result = await framework.analyze_scenario(
                dataset_name,
                frame_range=(1, 50)  # 分析前50帧
            )
            analysis_results.append(result)
            
            # 显示简要结果
            stats = result.get('data_statistics', {})
            risk_info = result.get('traditional_risk_assessment', {})
            
            print(f"  ✅ 分析完成:")
            print(f"     车辆数: {stats.get('total_vehicles', 'N/A')}")
            print(f"     时间跨度: {stats.get('time_span', 'N/A')}")
            
            if 'risk_classification' in risk_info:
                risk_class = risk_info['risk_classification']
                print(f"     风险等级: {risk_class.get('overall_level', 'N/A')}")
                print(f"     风险值: {risk_class.get('overall_risk', 0):.3f}")
            
        except Exception as e:
            print(f"  ❌ 分析失败: {e}")
    
    # 生成报告
    if analysis_results:
        print(f"\n📄 生成综合分析报告...")
        report_path = framework.generate_comprehensive_report(analysis_results)
        results_path = framework.save_analysis_results()
        
        print(f"\n✅ 演示完成！")
        print(f"   📋 分析报告: {report_path}")
        print(f"   💾 详细数据: {results_path}")
        print(f"   📊 分析场景数: {len(analysis_results)}")
    else:
        print("\n❌ 没有成功的分析结果")

async def dataset_analysis():
    """数据集分析功能"""
    print("\n📚 数据集分析模式")
    
    # 初始化框架
    framework = DriveMindFramework()
    
    # 显示可用数据集
    available = framework.data_loader.available_datasets
    if not available:
        print("❌ 没有可用的数据集！")
        return
    
    print("可用数据集:")
    for i, dataset in enumerate(available, 1):
        print(f"  {i}. {dataset.upper()}")
    
    # 用户选择
    try:
        choice = input(f"\n请选择数据集 (1-{len(available)}) 或按回车键分析所有: ").strip()
        
        if choice == "":
            # 分析所有数据集
            selected_datasets = available
        else:
            idx = int(choice) - 1
            if 0 <= idx < len(available):
                selected_datasets = [available[idx]]
            else:
                print("❌ 无效选择！")
                return
    except ValueError:
        print("❌ 无效输入！")
        return
    
    # 加载和分析
    loaded_datasets = framework.load_datasets(selected_datasets, max_recordings_per_dataset=3)
    
    analysis_results = []
    for dataset_name in loaded_datasets:
        print(f"\n🔍 详细分析 {dataset_name.upper()}...")
        result = await framework.analyze_scenario(dataset_name)
        analysis_results.append(result)
    
    # 生成报告
    if analysis_results:
        report_path = framework.generate_comprehensive_report(analysis_results)
        print(f"\n✅ 分析完成！报告: {report_path}")

def risk_assessment_demo():
    """风险评估演示"""
    print("\n⚠️  风险评估演示")
    
    from risk_assessment.traditional_risk import TraditionalRiskAssessment
    import pandas as pd
    import numpy as np
    
    # 创建测试场景
    print("🔧 创建测试场景...")
    
    # 场景1：正常跟车
    normal_scenario = pd.DataFrame({
        'frame': [1, 1, 2, 2],
        'trackId': [1, 2, 1, 2],
        'xCenter': [10, 30, 11, 31],
        'yCenter': [5, 5, 5, 5],
        'xVelocity': [15, 15, 15, 15],
        'yVelocity': [0, 0, 0, 0],
        'width': [2.0, 2.0, 2.0, 2.0],
        'length': [4.5, 4.5, 4.5, 4.5]
    })
    
    # 场景2：危险接近
    risky_scenario = pd.DataFrame({
        'frame': [1, 1, 2, 2],
        'trackId': [1, 2, 1, 2], 
        'xCenter': [10, 15, 12, 16],
        'yCenter': [5, 5, 5, 5],
        'xVelocity': [20, 10, 20, 10],
        'yVelocity': [0, 0, 0, 0],
        'width': [2.0, 2.0, 2.0, 2.0],
        'length': [4.5, 4.5, 4.5, 4.5]
    })
    
    # 初始化风险评估器
    risk_assessor = TraditionalRiskAssessment()
    
    # 分析场景
    scenarios = [
        ("正常跟车场景", normal_scenario),
        ("危险接近场景", risky_scenario)
    ]
    
    for name, scenario_data in scenarios:
        print(f"\n📊 分析 {name}...")
        result = risk_assessor.assess_scenario_risk(scenario_data, "highway")
        
        if 'risk_classification' in result:
            classification = result['risk_classification']
            print(f"  风险等级: {classification.get('overall_level', 'N/A')}")
            print(f"  风险值: {classification.get('overall_risk', 0):.3f}")
        
        # 生成详细报告
        report = risk_assessor.generate_risk_report(result, "highway")
        print(f"  详细报告:")
        print("  " + "\n  ".join(report.split('\n')[:10]))  # 显示前10行

async def llm_reasoning_demo():
    """LLM推理演示"""
    print("\n🧠 LLM推理演示")
    
    from llm_integration.llm_reasoner import LLMReasoner
    
    # 创建测试场景
    test_scenario = {
        'ego_vehicle': {
            'id': 1,
            'position': [50.0, 5.0],
            'speed': 25.0,
            'behavior': 'car_following'
        },
        'environment': {
            'vehicle_count': 3,
            'closest_distance': 15.0,
            'potential_conflicts': 1
        },
        'motion_features': {
            'is_accelerating': False,
            'is_braking': True,
            'is_turning': False
        },
        'scenario_type': 'highway',
        'risk_level': 'high'
    }
    
    # 初始化LLM推理器
    reasoner = LLMReasoner()
    
    print("🔍 执行场景分析...")
    analysis = await reasoner.analyze_scenario(test_scenario)
    print(f"场景理解: {analysis.get('scenario_understanding', 'N/A')[:100]}...")
    
    print("\n⚠️  执行风险评估...")
    risk_assessment = await reasoner.assess_risk_with_llm(test_scenario, {'overall_risk': 0.7})
    print(f"融合风险等级: {risk_assessment.get('level', 'N/A')}")
    print(f"LLM风险分析: {risk_assessment.get('explanation', 'N/A')[:100]}...")
    
    print("\n🎯 生成驾驶决策...")
    decision = await reasoner.make_decision(test_scenario, risk_assessment)
    print(f"推荐动作: {decision.get('recommended_action', 'N/A')}")
    print(f"置信度: {decision.get('confidence', 0):.2f}")
    print(f"安全验证: {'通过' if decision.get('is_safe', False) else '需要检查'}")

def corpus_building_demo():
    """语料库构建演示"""
    print("\n📚 语料库构建演示")
    
    from llm_integration.corpus_builder import CorpusBuilder
    import pandas as pd
    
    # 创建示例轨迹数据
    print("🔧 创建示例轨迹数据...")
    sample_tracks = pd.DataFrame({
        'frame': list(range(1, 51)) * 2,  # 50帧，2辆车
        'trackId': [1] * 50 + [2] * 50,
        'xCenter': list(range(0, 50)) + list(range(10, 60)),
        'yCenter': [5] * 50 + [5] * 50,
        'xVelocity': [15] * 50 + [20] * 50,
        'yVelocity': [0] * 100,
        'heading': [0] * 100,
        'width': [2.0] * 100,
        'length': [4.5] * 100
    })
    
    # 初始化语料库构建器
    builder = CorpusBuilder()
    
    # 提取场景特征
    print("🔍 提取场景特征...")
    scenarios = builder.extract_scenario_features(sample_tracks)
    print(f"提取到 {len(scenarios)} 个场景")
    
    # 构建语料库条目
    print("📝 构建语料库条目...")
    corpus_entries = []
    for scenario in scenarios[:5]:  # 处理前5个场景
        entry = builder.build_corpus_entry(scenario, 'highway')
        corpus_entries.append(entry)
        print(f"  场景 {entry['id']}: {entry['description'][:80]}...")
    
    # 保存语料库
    if corpus_entries:
        output_file = builder.save_corpus(corpus_entries, 'demo_corpus.json')
        print(f"\n✅ 语料库已保存: {output_file}")

def system_status_check():
    """系统状态检查"""
    print("\n🔧 系统状态检查")
    
    print("📊 检查数据集状态...")
    framework = DriveMindFramework()
    available = framework.data_loader.available_datasets
    
    if available:
        print(f"  ✅ 可用数据集: {available}")
        for dataset in available:
            data_path = framework.data_loader.dataset_paths[dataset]
            files = list(data_path.glob("*_tracks.csv")) if data_path.exists() else []
            print(f"    {dataset.upper()}: {len(files)} 个记录文件")
    else:
        print("  ❌ 没有可用的数据集")
    
    print("\n🧠 检查LLM状态...")
    try:
        from llm_integration.llm_reasoner import LLMReasoner
        reasoner = LLMReasoner()
        if reasoner.llm_available:
            print("  ✅ LLM服务可用")
        else:
            print("  ⚠️  LLM服务不可用 (将使用模拟响应)")
    except Exception as e:
        print(f"  ❌ LLM检查失败: {e}")
    
    print("\n⚠️  检查风险评估模块...")
    try:
        from risk_assessment.traditional_risk import TraditionalRiskAssessment
        risk_assessor = TraditionalRiskAssessment()
        print("  ✅ 风险评估模块正常")
    except Exception as e:
        print(f"  ❌ 风险评估模块错误: {e}")
    
    print("\n📚 检查语料库构建模块...")
    try:
        from llm_integration.corpus_builder import CorpusBuilder
        builder = CorpusBuilder()
        print("  ✅ 语料库构建模块正常")
    except Exception as e:
        print(f"  ❌ 语料库构建模块错误: {e}")

def configure_settings():
    """配置设置"""
    print("\n⚙️  配置设置")
    print("当前支持的配置项:")
    print("1. 性能模式: fast/balanced/accurate")
    print("2. LLM启用: true/false")
    print("3. 安全阈值: 0.0-1.0")
    print("4. 数据路径配置")
    print("\n配置文件位置: DriveMind/config.json")
    print("请手动编辑配置文件后重启系统。")

async def main():
    """主函数"""
    print_banner()
    print("\n🌟 欢迎使用 DriveMind - 知识增强的自动驾驶决策框架!")
    print("📖 论文: Knowledge-enhanced Contextual Decision-making for Autonomous Driving via Large Language Models")
    
    while True:
        show_menu()
        
        try:
            choice = input("\n请选择功能 (0-8): ").strip()
            
            if choice == "0":
                print("\n👋 感谢使用 DriveMind! 再见!")
                break
            elif choice == "1":
                await quick_demo()
            elif choice == "2":
                await dataset_analysis()
            elif choice == "3":
                risk_assessment_demo()
            elif choice == "4":
                await llm_reasoning_demo()
            elif choice == "5":
                corpus_building_demo()
            elif choice == "6":
                print("\n📊 论文图表生成功能正在开发中...")
                print("敬请期待可视化模块的完成!")
            elif choice == "7":
                system_status_check()
            elif choice == "8":
                configure_settings()
            else:
                print("❌ 无效选择，请重新输入!")
                
        except KeyboardInterrupt:
            print("\n\n👋 用户中断，退出系统!")
            break
        except Exception as e:
            print(f"\n❌ 执行出错: {e}")
            print("请检查系统配置或联系开发者。")
        
        input("\n按回车键继续...")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 程序已退出!")
    except Exception as e:
        print(f"\n❌ 系统错误: {e}")
        print("请检查Python环境和依赖库安装。")
