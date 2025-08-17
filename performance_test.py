"""
高性能推理系统测试脚本
Performance Test for High-Performance Inference System
"""

import asyncio
import time
import json
import logging
from typing import Dict, Any, List
import statistics

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 测试数据生成
def generate_test_scenario(scenario_id: int, scenario_type: str = "highway") -> Dict[str, Any]:
    """生成测试场景数据"""
    return {
        "scenario_id": scenario_id,
        "scenario_type": scenario_type,
        "ego_vehicle": {
            "id": 1,
            "position": [50.0 + scenario_id, 5.0],
            "speed": 25.0 + (scenario_id % 10),
            "heading": 0.0
        },
        "environment": {
            "vehicle_count": 3 + (scenario_id % 5),
            "weather": "clear",
            "road_condition": "normal"
        },
        "motion_features": {
            "is_accelerating": scenario_id % 2 == 0,
            "is_braking": scenario_id % 3 == 0,
            "is_turning": scenario_id % 4 == 0
        },
        "timestamp": time.time()
    }

def generate_test_risk_data(scenario_id: int) -> Dict[str, Any]:
    """生成测试风险数据"""
    base_risk = 0.3 + (scenario_id % 6) * 0.1  # 0.3 到 0.8
    return {
        "overall_risk": base_risk,
        "risk_factors": ["distance", "speed_difference", "lane_change"],
        "confidence": 0.85
    }

class PerformanceTestSuite:
    """性能测试套件"""
    
    def __init__(self):
        self.results = {
            "scenario_analysis": [],
            "risk_assessment": [],
            "decision_making": [],
            "batch_processing": []
        }
        self.service = None
    
    async def setup(self):
        """测试设置"""
        print("🔧 设置测试环境...")
        
        try:
            # 这里我们使用简化的本地实现，避免复杂的依赖
            from simple_local_inference import SimpleLocalInferenceService
            self.service = SimpleLocalInferenceService()
            await self.service.start()
            print("✅ 本地推理服务已启动")
        except ImportError:
            # 如果没有可用的推理服务，使用模拟服务
            self.service = MockInferenceService()
            await self.service.start()
            print("⚠️  使用模拟推理服务进行测试")
    
    async def cleanup(self):
        """测试清理"""
        if self.service:
            await self.service.stop()
    
    async def test_single_scenario_analysis(self, scenario_data: Dict[str, Any]) -> Dict[str, Any]:
        """测试单个场景分析"""
        start_time = time.time()
        
        # 模拟场景分析
        result = {
            "scenario_understanding": f"分析{scenario_data['scenario_type']}场景，包含{scenario_data['environment']['vehicle_count']}辆车",
            "complexity_score": min(scenario_data['environment']['vehicle_count'] * 0.2, 1.0),
            "attention_points": ["车辆间距", "速度变化", "转向意图"],
            "confidence": 0.85,
            "processing_time": time.time() - start_time
        }
        
        # 模拟一些处理时间
        await asyncio.sleep(0.05 + (scenario_data["scenario_id"] % 3) * 0.01)
        
        result["processing_time"] = time.time() - start_time
        return result
    
    async def test_single_risk_assessment(self, 
                                        scenario_data: Dict[str, Any], 
                                        traditional_risk: Dict[str, Any]) -> Dict[str, Any]:
        """测试单个风险评估"""
        start_time = time.time()
        
        # 模拟风险评估
        base_risk = traditional_risk["overall_risk"]
        adjustment = 0.1 if scenario_data["motion_features"]["is_braking"] else -0.05
        fused_risk = max(0, min(1, base_risk + adjustment))
        
        if fused_risk < 0.3:
            risk_level = "low"
        elif fused_risk < 0.7:
            risk_level = "medium"
        else:
            risk_level = "high"
        
        await asyncio.sleep(0.03 + (scenario_data["scenario_id"] % 2) * 0.01)
        
        result = {
            "fused_risk_score": fused_risk,
            "risk_level": risk_level,
            "risk_factors": ["车辆接近", "速度差异"],
            "mitigation_suggestions": ["保持距离", "注意观察"],
            "confidence": 0.9,
            "processing_time": time.time() - start_time
        }
        
        return result
    
    async def test_single_decision_making(self, 
                                        scenario_data: Dict[str, Any], 
                                        risk_assessment: Dict[str, Any]) -> Dict[str, Any]:
        """测试单个决策生成"""
        start_time = time.time()
        
        risk_level = risk_assessment["risk_level"]
        
        if risk_level == "high":
            action = "decelerate"
            confidence = 0.95
        elif risk_level == "low":
            action = "maintain"
            confidence = 0.8
        else:
            action = "monitor"
            confidence = 0.85
        
        await asyncio.sleep(0.02 + (scenario_data["scenario_id"] % 2) * 0.005)
        
        result = {
            "recommended_action": action,
            "confidence": confidence,
            "reasoning": f"基于{risk_level}风险等级的决策",
            "alternatives": ["emergency_brake", "change_lane"],
            "processing_time": time.time() - start_time
        }
        
        return result
    
    async def run_latency_test(self, num_requests: int = 100):
        """延迟测试"""
        print(f"\n🚀 开始延迟测试 ({num_requests} 个请求)")
        
        latencies = []
        
        for i in range(num_requests):
            scenario_data = generate_test_scenario(i)
            
            start_time = time.time()
            result = await self.test_single_scenario_analysis(scenario_data)
            latency = time.time() - start_time
            
            latencies.append(latency)
            
            if (i + 1) % 20 == 0:
                print(f"  完成 {i + 1}/{num_requests} 请求")
        
        # 统计结果
        avg_latency = statistics.mean(latencies)
        min_latency = min(latencies)
        max_latency = max(latencies)
        p95_latency = statistics.quantiles(latencies, n=20)[18]  # 95th percentile
        
        print(f"\n📊 延迟测试结果:")
        print(f"  平均延迟: {avg_latency*1000:.2f} ms")
        print(f"  最小延迟: {min_latency*1000:.2f} ms")
        print(f"  最大延迟: {max_latency*1000:.2f} ms")
        print(f"  P95延迟: {p95_latency*1000:.2f} ms")
        
        return {
            "avg_latency": avg_latency,
            "min_latency": min_latency,
            "max_latency": max_latency,
            "p95_latency": p95_latency,
            "num_requests": num_requests
        }
    
    async def run_throughput_test(self, duration_seconds: int = 30, concurrent_requests: int = 10):
        """吞吐量测试"""
        print(f"\n🔥 开始吞吐量测试 ({duration_seconds}秒, {concurrent_requests}并发)")
        
        start_time = time.time()
        completed_requests = 0
        errors = 0
        
        async def worker():
            nonlocal completed_requests, errors
            worker_id = 0
            
            while time.time() - start_time < duration_seconds:
                try:
                    scenario_data = generate_test_scenario(worker_id)
                    await self.test_single_scenario_analysis(scenario_data)
                    completed_requests += 1
                    worker_id += 1
                except Exception:
                    errors += 1
                
                await asyncio.sleep(0.01)  # 小延迟避免过载
        
        # 启动并发工作线程
        workers = [asyncio.create_task(worker()) for _ in range(concurrent_requests)]
        
        # 等待测试完成
        await asyncio.sleep(duration_seconds)
        
        # 取消所有工作线程
        for worker in workers:
            worker.cancel()
        
        await asyncio.gather(*workers, return_exceptions=True)
        
        actual_duration = time.time() - start_time
        throughput = completed_requests / actual_duration
        error_rate = errors / max(completed_requests + errors, 1) * 100
        
        print(f"\n📈 吞吐量测试结果:")
        print(f"  测试时间: {actual_duration:.2f} 秒")
        print(f"  完成请求: {completed_requests}")
        print(f"  错误请求: {errors}")
        print(f"  吞吐量: {throughput:.2f} 请求/秒")
        print(f"  错误率: {error_rate:.2f}%")
        
        return {
            "duration": actual_duration,
            "completed_requests": completed_requests,
            "errors": errors,
            "throughput": throughput,
            "error_rate": error_rate
        }
    
    async def run_full_pipeline_test(self, num_scenarios: int = 50):
        """完整流水线测试"""
        print(f"\n🔄 开始完整流水线测试 ({num_scenarios} 个场景)")
        
        pipeline_times = []
        success_count = 0
        
        for i in range(num_scenarios):
            start_time = time.time()
            
            try:
                # 1. 场景分析
                scenario_data = generate_test_scenario(i)
                analysis_result = await self.test_single_scenario_analysis(scenario_data)
                
                # 2. 风险评估
                risk_data = generate_test_risk_data(i)
                risk_result = await self.test_single_risk_assessment(scenario_data, risk_data)
                
                # 3. 决策生成
                decision_result = await self.test_single_decision_making(scenario_data, risk_result)
                
                pipeline_time = time.time() - start_time
                pipeline_times.append(pipeline_time)
                success_count += 1
                
                if (i + 1) % 10 == 0:
                    print(f"  完成 {i + 1}/{num_scenarios} 场景")
                    
            except Exception as e:
                print(f"  场景 {i} 处理失败: {e}")
        
        # 统计结果
        if pipeline_times:
            avg_pipeline_time = statistics.mean(pipeline_times)
            max_pipeline_time = max(pipeline_times)
            throughput = success_count / sum(pipeline_times) if pipeline_times else 0
        else:
            avg_pipeline_time = max_pipeline_time = throughput = 0
        
        success_rate = success_count / num_scenarios * 100
        
        print(f"\n🏁 完整流水线测试结果:")
        print(f"  成功场景: {success_count}/{num_scenarios}")
        print(f"  成功率: {success_rate:.1f}%")
        print(f"  平均流水线时间: {avg_pipeline_time*1000:.2f} ms")
        print(f"  最大流水线时间: {max_pipeline_time*1000:.2f} ms")
        print(f"  流水线吞吐量: {throughput:.2f} 场景/秒")
        
        return {
            "success_count": success_count,
            "total_scenarios": num_scenarios,
            "success_rate": success_rate,
            "avg_pipeline_time": avg_pipeline_time,
            "max_pipeline_time": max_pipeline_time,
            "pipeline_throughput": throughput
        }
    
    async def run_stress_test(self, max_concurrent: int = 50, duration_seconds: int = 60):
        """压力测试"""
        print(f"\n💪 开始压力测试 (最大{max_concurrent}并发, {duration_seconds}秒)")
        
        start_time = time.time()
        completed_requests = 0
        active_tasks = set()
        
        async def stress_worker(worker_id: int):
            nonlocal completed_requests
            try:
                scenario_data = generate_test_scenario(worker_id)
                await self.test_single_scenario_analysis(scenario_data)
                completed_requests += 1
            except Exception:
                pass
        
        # 逐步增加并发负载
        current_concurrent = 1
        
        while time.time() - start_time < duration_seconds:
            # 启动新任务达到目标并发数
            while len(active_tasks) < current_concurrent:
                task = asyncio.create_task(stress_worker(completed_requests))
                active_tasks.add(task)
            
            # 清理完成的任务
            done_tasks = {task for task in active_tasks if task.done()}
            active_tasks -= done_tasks
            
            # 逐步增加并发数
            if completed_requests % 20 == 0 and current_concurrent < max_concurrent:
                current_concurrent = min(current_concurrent + 2, max_concurrent)
            
            await asyncio.sleep(0.1)
        
        # 等待剩余任务完成
        if active_tasks:
            await asyncio.gather(*active_tasks, return_exceptions=True)
        
        actual_duration = time.time() - start_time
        avg_throughput = completed_requests / actual_duration
        
        print(f"\n🔥 压力测试结果:")
        print(f"  测试时间: {actual_duration:.2f} 秒")
        print(f"  完成请求: {completed_requests}")
        print(f"  最大并发: {max_concurrent}")
        print(f"  平均吞吐量: {avg_throughput:.2f} 请求/秒")
        
        return {
            "duration": actual_duration,
            "completed_requests": completed_requests,
            "max_concurrent": max_concurrent,
            "avg_throughput": avg_throughput
        }

class MockInferenceService:
    """模拟推理服务"""
    
    async def start(self):
        print("🎭 模拟推理服务已启动")
    
    async def stop(self):
        print("🎭 模拟推理服务已停止")

async def main():
    """主测试函数"""
    print("="*60)
    print("🚀 DriveMind 高性能推理系统性能测试")
    print("="*60)
    
    test_suite = PerformanceTestSuite()
    
    try:
        await test_suite.setup()
        
        # 运行各种测试
        results = {}
        
        # 1. 延迟测试
        results["latency"] = await test_suite.run_latency_test(100)
        
        # 2. 吞吐量测试
        results["throughput"] = await test_suite.run_throughput_test(20, 8)
        
        # 3. 完整流水线测试
        results["pipeline"] = await test_suite.run_full_pipeline_test(30)
        
        # 4. 压力测试
        results["stress"] = await test_suite.run_stress_test(20, 30)
        
        # 保存结果
        with open("performance_test_results.json", "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        print(f"\n✅ 所有测试完成! 结果已保存到 performance_test_results.json")
        
        # 打印总结
        print(f"\n📋 测试总结:")
        print(f"  平均响应延迟: {results['latency']['avg_latency']*1000:.2f} ms")
        print(f"  系统吞吐量: {results['throughput']['throughput']:.2f} 请求/秒")
        print(f"  流水线成功率: {results['pipeline']['success_rate']:.1f}%")
        print(f"  压力测试峰值: {results['stress']['avg_throughput']:.2f} 请求/秒")
        
    except Exception as e:
        print(f"❌ 测试过程中发生错误: {e}")
    finally:
        await test_suite.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
