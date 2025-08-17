"""
实时Ollama推理测试
Real-time Ollama Inference Test
"""

import asyncio
import time
import json
from typing import Dict, Any

async def test_ollama_inference():
    """测试Ollama推理功能"""
    print("🧪 开始Ollama推理测试...")
    
    try:
        from production_ollama_inference import (
            get_ollama_inference, 
            TaskPriority,
            quick_scenario_analysis,
            quick_risk_assessment
        )
        
        # 获取推理引擎
        print("🚀 初始化Ollama推理引擎...")
        inference_engine = await get_ollama_inference()
        
        # 等待模型就绪
        await asyncio.sleep(2)
        
        # 1. 基本推理测试
        print("\n📝 基本推理测试...")
        result = await inference_engine.submit_and_wait(
            "你是自动驾驶助手。",
            "简单说明自动驾驶的主要挑战",
            TaskPriority.ANALYSIS,
            max_tokens=100,
            timeout=10.0
        )
        
        if result.get("success"):
            print(f"✅ 基本推理成功:")
            print(f"   响应: {result['content'][:100]}...")
            print(f"   耗时: {result.get('processing_time', 0):.3f}s")
            print(f"   缓存: {'是' if result.get('cached') else '否'}")
        else:
            print(f"❌ 基本推理失败: {result.get('error')}")
        
        # 2. 场景分析测试
        print("\n🔍 场景分析测试...")
        scenario_data = {
            "scenario_type": "highway",
            "vehicle_count": 5,
            "ego_speed": 80,
            "environment": {"weather": "clear", "traffic": "moderate"}
        }
        
        start_time = time.time()
        analysis = await quick_scenario_analysis(inference_engine, scenario_data)
        analysis_time = time.time() - start_time
        
        print(f"✅ 场景分析完成:")
        print(f"   分析结果: {analysis[:150]}...")
        print(f"   耗时: {analysis_time:.3f}s")
        
        # 3. 风险评估测试
        print("\n⚠️  风险评估测试...")
        start_time = time.time()
        risk_level, adjustment = await quick_risk_assessment(
            inference_engine, 
            0.65, 
            "高速公路场景，车辆密度适中，天气晴朗"
        )
        risk_time = time.time() - start_time
        
        print(f"✅ 风险评估完成:")
        print(f"   风险等级: {risk_level}")
        print(f"   调整因子: {adjustment}")
        print(f"   耗时: {risk_time:.3f}s")
        
        # 4. 批量处理测试
        print("\n🔄 批量处理测试...")
        start_time = time.time()
        
        tasks = []
        for i in range(5):
            task = inference_engine.submit_and_wait(
                "你是交通分析专家。",
                f"分析场景{i+1}的交通风险",
                TaskPriority.ANALYSIS,
                max_tokens=50,
                timeout=5.0
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks)
        batch_time = time.time() - start_time
        
        successful = sum(1 for r in results if r.get("success"))
        print(f"✅ 批量处理完成:")
        print(f"   成功: {successful}/5")
        print(f"   总耗时: {batch_time:.3f}s")
        print(f"   平均耗时: {batch_time/5:.3f}s")
        
        # 5. 性能统计
        print("\n📊 性能统计:")
        stats = inference_engine.get_stats()
        print(f"   总请求数: {stats['total_requests']}")
        print(f"   缓存命中率: {stats['cache_hit_rate']:.1f}%")
        print(f"   平均响应时间: {stats['avg_response_time']:.3f}s")
        print(f"   当前队列大小: {stats['queue_size']}")
        print(f"   活跃任务数: {stats['active_tasks']}")
        print(f"   错误数: {stats['errors']}")
        
        # 6. 健康检查
        print("\n🏥 健康检查:")
        health = await inference_engine.health_check()
        print(f"   系统健康: {'✅' if health['healthy'] else '❌'}")
        print(f"   模型就绪: {'✅' if health['model_ready'] else '❌'}")
        print(f"   健康检查耗时: {health.get('response_time', 0):.3f}s")
        
        print("\n🎉 所有测试完成!")
        return True
        
    except ImportError:
        print("❌ 无法导入Ollama推理模块")
        return False
    except Exception as e:
        print(f"❌ 测试过程中发生错误: {e}")
        return False

async def test_simple_scenario():
    """测试简单的驾驶场景推理"""
    print("\n🚗 驾驶场景推理测试...")
    
    try:
        from production_ollama_inference import get_ollama_inference, TaskPriority
        
        inference_engine = await get_ollama_inference()
        
        # 模拟真实驾驶场景
        scenarios = [
            {
                "name": "高速跟车",
                "prompt": "高速公路上跟随前车行驶，前车突然减速，距离20米，速度80km/h，应该如何应对？"
            },
            {
                "name": "十字路口",
                "prompt": "接近信号灯十字路口，黄灯刚亮，距离停止线30米，速度50km/h，应该继续还是停车？"
            },
            {
                "name": "变道决策",
                "prompt": "左侧车道有超车空间，但后方有车辆快速接近，当前速度60km/h，是否应该变道？"
            }
        ]
        
        for scenario in scenarios:
            print(f"\n📋 场景: {scenario['name']}")
            
            start_time = time.time()
            result = await inference_engine.submit_and_wait(
                "你是专业的自动驾驶安全顾问。给出简洁明确的驾驶建议，重点关注安全。",
                scenario["prompt"],
                TaskPriority.SAFETY,
                max_tokens=150,
                temperature=0.2,
                timeout=8.0
            )
            
            response_time = time.time() - start_time
            
            if result.get("success"):
                print(f"   💡 建议: {result['content']}")
                print(f"   ⏱️  响应时间: {response_time:.3f}s")
                print(f"   📦 缓存: {'命中' if result.get('cached') else '新生成'}")
            else:
                print(f"   ❌ 推理失败: {result.get('error')}")
        
        return True
        
    except Exception as e:
        print(f"❌ 场景测试失败: {e}")
        return False

async def main():
    """主测试函数"""
    print("="*60)
    print("🚀 DriveMind Ollama实时推理系统测试")
    print("="*60)
    
    # 基本功能测试
    success1 = await test_ollama_inference()
    
    if success1:
        # 场景推理测试
        success2 = await test_simple_scenario()
        
        if success1 and success2:
            print(f"\n✅ 所有测试通过! Ollama推理系统运行正常")
        else:
            print(f"\n⚠️  部分测试失败，请检查配置")
    else:
        print(f"\n❌ 基础测试失败，请检查Ollama服务状态")
    
    # 清理资源
    try:
        from production_ollama_inference import cleanup_ollama_inference
        await cleanup_ollama_inference()
        print("\n🧹 资源清理完成")
    except:
        pass

if __name__ == "__main__":
    asyncio.run(main())
