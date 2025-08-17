#!/usr/bin/env python3
"""
LLM + NC Field 集成脚本
Integration script for LLM Advisory System with NC Field Model

将实时LLM建议系统与现有NC Field风险场模型完整集成
"""

import sys
import os
sys.path.append('/home/coder-gw/autodrive/DriveMind')
sys.path.append('/home/coder-gw/autodrive/risk-field-model-python')

import asyncio
import time
import numpy as np
from typing import Dict, List, Any, Optional
import json

# DriveMind框架组件
try:
    from risk_assessment.traditional_risk import TraditionalRiskAssessment
    from llm_integration.realtime_llm_advisory_v2 import RealTimeLLMAdvisorySystem
    DRIVEMIND_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ DriveMind组件导入失败: {e}")
    DRIVEMIND_AVAILABLE = False

# NC Field风险场模型
try:
    from risk_field_model import RiskFieldModel
    NC_FIELD_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ NC Field模型导入失败: {e}")
    NC_FIELD_AVAILABLE = False

class IntegratedLLMRiskAdvisor:
    """集成LLM风险建议系统
    
    结合NC Field风险场模型与LLM建议生成，提供完整的实时驾驶建议
    """
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        
        # 初始化组件
        self.nc_field_model = None
        self.traditional_risk = None
        self.llm_advisory = None
        
        self._initialize_components()
        
        # 集成统计
        self.integration_stats = {
            "nc_field_processing_time": 0.0,
            "traditional_risk_time": 0.0,
            "llm_generation_time": 0.0,
            "total_integration_time": 0.0,
            "successful_integrations": 0,
            "failed_integrations": 0
        }
        
        print("🔗 集成LLM风险建议系统初始化完成")
        self._print_component_status()
    
    def _initialize_components(self):
        """初始化各组件"""
        
        # 1. 初始化NC Field模型
        if NC_FIELD_AVAILABLE:
            try:
                self.nc_field_model = RiskFieldModel()
                print("✅ NC Field模型初始化成功")
            except Exception as e:
                print(f"❌ NC Field模型初始化失败: {e}")
        
        # 2. 初始化传统风险评估
        if DRIVEMIND_AVAILABLE:
            try:
                self.traditional_risk = TraditionalRiskAssessment()
                print("✅ 传统风险评估初始化成功")
            except Exception as e:
                print(f"❌ 传统风险评估初始化失败: {e}")
        
        # 3. 初始化LLM建议系统
        try:
            from llm_integration.realtime_llm_advisory_v2 import RealTimeLLMAdvisorySystem
            self.llm_advisory = RealTimeLLMAdvisorySystem()
            print("✅ LLM建议系统初始化成功")
        except Exception as e:
            print(f"❌ LLM建议系统初始化失败: {e}")
    
    def _print_component_status(self):
        """打印组件状态"""
        print("\n📊 组件状态总览:")
        print(f"   NC Field模型: {'✅' if self.nc_field_model else '❌'}")
        print(f"   传统风险评估: {'✅' if self.traditional_risk else '❌'}")
        print(f"   LLM建议系统: {'✅' if self.llm_advisory else '❌'}")
        
        # 系统能力评估
        capability_score = sum([
            1 if self.nc_field_model else 0,
            1 if self.traditional_risk else 0,
            1 if self.llm_advisory else 0
        ])
        
        print(f"\n🎯 系统完整度: {capability_score}/3 ({capability_score/3*100:.0f}%)")
        
        if capability_score == 3:
            print("🚀 所有组件正常，可提供完整LLM+NC Field建议服务")
        elif capability_score >= 2:
            print("⚠️ 部分组件可用，提供降级建议服务")
        else:
            print("❌ 核心组件缺失，建议检查环境配置")
    
    async def generate_integrated_advice(self, vehicle_data: Dict) -> Dict:
        """生成集成建议
        
        Args:
            vehicle_data: 车辆数据，包含位置、速度、周围车辆等信息
            
        Returns:
            完整的驾驶建议，包含NC Field分析、传统风险评估和LLM建议
        """
        
        start_time = time.time()
        
        try:
            # 1. NC Field风险场分析
            nc_field_start = time.time()
            nc_field_result = await self._analyze_nc_field_risk(vehicle_data)
            self.integration_stats["nc_field_processing_time"] = time.time() - nc_field_start
            
            # 2. 传统风险评估
            traditional_start = time.time()
            traditional_result = await self._analyze_traditional_risk(vehicle_data)
            self.integration_stats["traditional_risk_time"] = time.time() - traditional_start
            
            # 3. LLM建议生成
            llm_start = time.time()
            llm_advice = await self._generate_llm_advice(
                nc_field_result, traditional_result, vehicle_data
            )
            self.integration_stats["llm_generation_time"] = time.time() - llm_start
            
            # 4. 整合结果
            integrated_result = self._integrate_results(
                nc_field_result, traditional_result, llm_advice, vehicle_data
            )
            
            # 5. 更新统计
            total_time = time.time() - start_time
            self.integration_stats["total_integration_time"] = total_time
            self.integration_stats["successful_integrations"] += 1
            
            print(f"✅ 集成建议生成完成 (总耗时: {total_time*1000:.1f}ms)")
            print(f"   NC Field: {self.integration_stats['nc_field_processing_time']*1000:.1f}ms")
            print(f"   传统风险: {self.integration_stats['traditional_risk_time']*1000:.1f}ms")
            print(f"   LLM生成: {self.integration_stats['llm_generation_time']*1000:.1f}ms")
            
            return integrated_result
            
        except Exception as e:
            self.integration_stats["failed_integrations"] += 1
            print(f"❌ 集成建议生成失败: {e}")
            
            # 返回降级建议
            return self._generate_fallback_integrated_advice(vehicle_data)
    
    async def _analyze_nc_field_risk(self, vehicle_data: Dict) -> Dict:
        """分析NC Field风险"""
        
        if self.nc_field_model:
            try:
                # 提取车辆位置和周围车辆信息
                ego_vehicle = vehicle_data.get("ego_vehicle", {})
                surrounding_vehicles = vehicle_data.get("surrounding_vehicles", [])
                
                # 构建NC Field输入数据
                risk_field_input = self._prepare_nc_field_input(ego_vehicle, surrounding_vehicles)
                
                # 计算风险场
                risk_field = self.nc_field_model.calculate_risk_field(**risk_field_input)
                
                # 分析风险场特征
                risk_analysis = self._analyze_risk_field_features(risk_field)
                
                return {
                    "model_available": True,
                    "risk_field": risk_field,
                    "max_risk": float(np.max(risk_field)),
                    "mean_risk": float(np.mean(risk_field)),
                    "risk_variance": float(np.var(risk_field)),
                    "temporal_risk": risk_analysis.get("temporal_trend", []),
                    "analysis": risk_analysis
                }
                
            except Exception as e:
                print(f"NC Field分析失败: {e}")
                return self._generate_simulated_nc_field_data(vehicle_data)
        else:
            return self._generate_simulated_nc_field_data(vehicle_data)
    
    async def _analyze_traditional_risk(self, vehicle_data: Dict) -> Dict:
        """分析传统风险指标"""
        
        if self.traditional_risk:
            try:
                # 使用传统风险评估模块
                risk_result = self.traditional_risk.assess_risk(vehicle_data)
                
                return {
                    "model_available": True,
                    "min_ttc": risk_result.get("min_ttc", float("inf")),
                    "safety_margin": risk_result.get("safety_margin", 1.0),
                    "collision_prob": risk_result.get("collision_probability", 0.0),
                    "risk_factors": risk_result.get("risk_factors", []),
                    "analysis": risk_result
                }
                
            except Exception as e:
                print(f"传统风险分析失败: {e}")
                return self._generate_simulated_traditional_risk(vehicle_data)
        else:
            return self._generate_simulated_traditional_risk(vehicle_data)
    
    async def _generate_llm_advice(self, 
                                 nc_field_result: Dict,
                                 traditional_result: Dict,
                                 vehicle_data: Dict) -> Dict:
        """生成LLM建议"""
        
        if self.llm_advisory:
            try:
                # 使用LLM建议系统生成建议
                advice = await self.llm_advisory.generate_real_time_advice(
                    nc_field_result, traditional_result, vehicle_data.get("ego_vehicle", {})
                )
                
                return {
                    "available": True,
                    "advice": advice,
                    "advice_dict": {
                        "title": advice.title,
                        "message": advice.message,
                        "reasoning": advice.reasoning,
                        "urgency": advice.urgency.value,
                        "confidence": advice.confidence,
                        "suggested_actions": advice.suggested_actions
                    }
                }
                
            except Exception as e:
                print(f"LLM建议生成失败: {e}")
                return self._generate_fallback_llm_advice(nc_field_result, traditional_result)
        else:
            return self._generate_fallback_llm_advice(nc_field_result, traditional_result)
    
    def _integrate_results(self, 
                          nc_field_result: Dict,
                          traditional_result: Dict,
                          llm_advice: Dict,
                          vehicle_data: Dict) -> Dict:
        """整合所有分析结果"""
        
        # 综合风险评估
        overall_risk = self._calculate_overall_risk(nc_field_result, traditional_result)
        
        # 建议优先级排序
        prioritized_actions = self._prioritize_actions(
            nc_field_result, traditional_result, llm_advice
        )
        
        # 构建完整响应
        integrated_result = {
            "timestamp": time.time(),
            "vehicle_id": vehicle_data.get("ego_vehicle", {}).get("id", "unknown"),
            
            # 风险分析
            "risk_analysis": {
                "overall_risk_level": overall_risk["level"],
                "overall_risk_score": overall_risk["score"],
                "nc_field_risk": nc_field_result.get("max_risk", 0.0),
                "traditional_risk": traditional_result.get("collision_prob", 0.0),
                "component_status": {
                    "nc_field_available": nc_field_result.get("model_available", False),
                    "traditional_available": traditional_result.get("model_available", False),
                    "llm_available": llm_advice.get("available", False)
                }
            },
            
            # LLM建议
            "llm_recommendation": llm_advice.get("advice_dict", {}),
            
            # 优先行动
            "prioritized_actions": prioritized_actions,
            
            # 详细数据
            "detailed_analysis": {
                "nc_field_analysis": nc_field_result,
                "traditional_risk_analysis": traditional_result,
                "llm_full_advice": llm_advice
            },
            
            # 性能指标
            "performance_metrics": {
                "nc_field_time_ms": self.integration_stats["nc_field_processing_time"] * 1000,
                "traditional_time_ms": self.integration_stats["traditional_risk_time"] * 1000,
                "llm_time_ms": self.integration_stats["llm_generation_time"] * 1000,
                "total_time_ms": self.integration_stats["total_integration_time"] * 1000
            }
        }
        
        return integrated_result
    
    def _calculate_overall_risk(self, nc_field_result: Dict, traditional_result: Dict) -> Dict:
        """计算综合风险等级"""
        
        nc_risk = nc_field_result.get("max_risk", 0.0)
        traditional_risk = traditional_result.get("collision_prob", 0.0)
        
        # 加权组合（NC Field权重更高）
        overall_score = 0.7 * nc_risk + 0.3 * traditional_risk
        
        # 风险等级分类
        if overall_score >= 0.8:
            level = "critical"
        elif overall_score >= 0.6:
            level = "high"
        elif overall_score >= 0.3:
            level = "medium"
        else:
            level = "low"
        
        return {
            "score": overall_score,
            "level": level,
            "nc_field_contribution": nc_risk,
            "traditional_contribution": traditional_risk
        }
    
    def _prioritize_actions(self, 
                           nc_field_result: Dict,
                           traditional_result: Dict,
                           llm_advice: Dict) -> List[Dict]:
        """优先级排序行动建议"""
        
        actions = []
        
        # 从LLM建议获取行动
        llm_actions = llm_advice.get("advice_dict", {}).get("suggested_actions", [])
        
        # 基于风险等级添加紧急行动
        overall_risk = self._calculate_overall_risk(nc_field_result, traditional_result)
        
        if overall_risk["level"] == "critical":
            actions.append({
                "priority": 1,
                "action": "立即采取紧急避让措施",
                "source": "integrated_analysis",
                "urgency": "critical"
            })
        
        # 添加LLM建议的行动
        for i, action in enumerate(llm_actions):
            actions.append({
                "priority": i + 2,
                "action": action,
                "source": "llm_recommendation",
                "urgency": llm_advice.get("advice_dict", {}).get("urgency", "medium")
            })
        
        # 基于传统风险添加行动
        if traditional_result.get("min_ttc", float("inf")) < 3.0:
            actions.append({
                "priority": len(actions) + 1,
                "action": "增加跟车距离，准备紧急制动",
                "source": "traditional_risk",
                "urgency": "high"
            })
        
        return actions
    
    # 辅助方法 - 数据处理
    def _prepare_nc_field_input(self, ego_vehicle: Dict, surrounding_vehicles: List) -> Dict:
        """准备NC Field模型输入数据"""
        
        # 简化的数据准备（实际需要根据NC Field模型接口调整）
        return {
            "ego_x": ego_vehicle.get("x", 0.0),
            "ego_y": ego_vehicle.get("y", 0.0),
            "ego_vx": ego_vehicle.get("vx", 0.0),
            "ego_vy": ego_vehicle.get("vy", 0.0),
            "vehicles": [
                {
                    "x": v.get("x", 0.0),
                    "y": v.get("y", 0.0),
                    "vx": v.get("vx", 0.0),
                    "vy": v.get("vy", 0.0)
                }
                for v in surrounding_vehicles
            ]
        }
    
    def _analyze_risk_field_features(self, risk_field: np.ndarray) -> Dict:
        """分析风险场特征"""
        
        # 找到风险热点
        high_risk_threshold = 0.7
        hotspots = np.where(risk_field > high_risk_threshold)
        
        # 计算风险梯度
        grad_y, grad_x = np.gradient(risk_field)
        gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)
        
        return {
            "hotspot_count": len(hotspots[0]),
            "max_gradient": float(np.max(gradient_magnitude)),
            "risk_distribution": {
                "concentrated": float(np.std(risk_field)) > 0.2,
                "dominant_direction": "front" if np.mean(risk_field[:25, :]) > np.mean(risk_field[25:, :]) else "rear"
            },
            "temporal_trend": [float(np.mean(risk_field))]  # 简化，实际需要历史数据
        }
    
    # 降级和模拟方法
    def _generate_simulated_nc_field_data(self, vehicle_data: Dict) -> Dict:
        """生成模拟NC Field数据"""
        
        # 基于车辆数据生成模拟风险场
        ego_vehicle = vehicle_data.get("ego_vehicle", {})
        surrounding_count = len(vehicle_data.get("surrounding_vehicles", []))
        
        # 简单的风险估算
        base_risk = min(0.1 + surrounding_count * 0.1, 0.8)
        speed_factor = min(ego_vehicle.get("speed", 0) / 100.0, 0.3)
        simulated_risk = base_risk + speed_factor
        
        return {
            "model_available": False,
            "risk_field": np.random.random((50, 50)) * simulated_risk,
            "max_risk": simulated_risk,
            "mean_risk": simulated_risk * 0.6,
            "risk_variance": simulated_risk * 0.1,
            "temporal_risk": [simulated_risk * 0.8, simulated_risk],
            "analysis": {"simulated": True}
        }
    
    def _generate_simulated_traditional_risk(self, vehicle_data: Dict) -> Dict:
        """生成模拟传统风险数据"""
        
        surrounding_count = len(vehicle_data.get("surrounding_vehicles", []))
        
        return {
            "model_available": False,
            "min_ttc": max(5.0 - surrounding_count, 1.0),
            "safety_margin": max(1.0 - surrounding_count * 0.1, 0.2),
            "collision_prob": min(surrounding_count * 0.1, 0.7),
            "risk_factors": ["simulated_risk"],
            "analysis": {"simulated": True}
        }
    
    def _generate_fallback_llm_advice(self, nc_field_result: Dict, traditional_result: Dict) -> Dict:
        """生成降级LLM建议"""
        
        max_risk = max(
            nc_field_result.get("max_risk", 0.0),
            traditional_result.get("collision_prob", 0.0)
        )
        
        if max_risk > 0.7:
            message = "检测到高风险情况，建议立即采取预防措施"
            urgency = "critical"
        elif max_risk > 0.4:
            message = "存在一定风险，建议提高警惕"
            urgency = "medium"
        else:
            message = "当前情况相对安全，保持正常驾驶"
            urgency = "low"
        
        return {
            "available": False,
            "advice_dict": {
                "title": "🛡️ 系统建议",
                "message": message,
                "reasoning": "基于风险分析的降级建议",
                "urgency": urgency,
                "confidence": 0.6,
                "suggested_actions": ["保持警惕", "观察周围环境"]
            }
        }
    
    def _generate_fallback_integrated_advice(self, vehicle_data: Dict) -> Dict:
        """生成降级集成建议"""
        
        return {
            "timestamp": time.time(),
            "vehicle_id": vehicle_data.get("ego_vehicle", {}).get("id", "unknown"),
            "risk_analysis": {
                "overall_risk_level": "unknown",
                "overall_risk_score": 0.5,
                "error": "系统组件不可用，建议检查配置"
            },
            "llm_recommendation": {
                "title": "⚠️ 系统错误",
                "message": "无法生成建议，请手动驾驶并保持警惕",
                "urgency": "medium"
            },
            "prioritized_actions": [
                {
                    "priority": 1,
                    "action": "手动控制车辆",
                    "source": "fallback",
                    "urgency": "high"
                }
            ]
        }
    
    def get_integration_stats(self) -> Dict:
        """获取集成统计信息"""
        
        total_attempts = (
            self.integration_stats["successful_integrations"] + 
            self.integration_stats["failed_integrations"]
        )
        
        success_rate = (
            self.integration_stats["successful_integrations"] / total_attempts
            if total_attempts > 0 else 0.0
        )
        
        return {
            "component_status": {
                "nc_field_available": self.nc_field_model is not None,
                "traditional_risk_available": self.traditional_risk is not None,
                "llm_advisory_available": self.llm_advisory is not None
            },
            "performance_stats": {
                "success_rate": success_rate,
                "total_attempts": total_attempts,
                "avg_nc_field_time_ms": self.integration_stats["nc_field_processing_time"] * 1000,
                "avg_traditional_time_ms": self.integration_stats["traditional_risk_time"] * 1000,
                "avg_llm_time_ms": self.integration_stats["llm_generation_time"] * 1000,
                "avg_total_time_ms": self.integration_stats["total_integration_time"] * 1000
            },
            "integration_health": "excellent" if success_rate > 0.9 else 
                                 "good" if success_rate > 0.7 else
                                 "poor" if success_rate > 0.5 else "critical"
        }

# 演示功能
async def demo_integrated_llm_advisor():
    """演示集成LLM建议系统"""
    
    print("🔗 启动集成LLM+NC Field建议系统演示")
    print("=" * 60)
    
    # 创建集成系统
    advisor = IntegratedLLMRiskAdvisor()
    
    # 模拟车辆数据
    test_scenarios = [
        {
            "name": "高速公路密集交通",
            "vehicle_data": {
                "ego_vehicle": {
                    "id": "ego_001",
                    "x": 100.0,
                    "y": 50.0,
                    "vx": 25.0,  # 90 km/h
                    "vy": 0.0,
                    "speed": 90,
                    "lane_id": 2
                },
                "surrounding_vehicles": [
                    {"x": 120.0, "y": 50.0, "vx": 22.0, "vy": 0.0},  # 前车
                    {"x": 80.0, "y": 50.0, "vx": 28.0, "vy": 0.0},   # 后车
                    {"x": 110.0, "y": 46.5, "vx": 24.0, "vy": 0.0},  # 左侧车辆
                    {"x": 90.0, "y": 53.5, "vx": 26.0, "vy": 0.0}    # 右侧车辆
                ]
            }
        },
        {
            "name": "城市道路正常交通",
            "vehicle_data": {
                "ego_vehicle": {
                    "id": "ego_002",
                    "x": 200.0,
                    "y": 25.0,
                    "vx": 15.0,  # 54 km/h
                    "vy": 0.0,
                    "speed": 54,
                    "lane_id": 1
                },
                "surrounding_vehicles": [
                    {"x": 250.0, "y": 25.0, "vx": 14.0, "vy": 0.0},  # 前车
                    {"x": 180.0, "y": 28.5, "vx": 16.0, "vy": 0.0}   # 右侧车辆
                ]
            }
        },
        {
            "name": "高风险紧急制动场景",
            "vehicle_data": {
                "ego_vehicle": {
                    "id": "ego_003",
                    "x": 300.0,
                    "y": 75.0,
                    "vx": 30.0,  # 108 km/h
                    "vy": 0.0,
                    "speed": 108,
                    "lane_id": 3
                },
                "surrounding_vehicles": [
                    {"x": 315.0, "y": 75.0, "vx": 5.0, "vy": 0.0},   # 前方缓慢车辆
                    {"x": 310.0, "y": 71.5, "vx": 8.0, "vy": 0.0},   # 前方左侧慢车
                    {"x": 305.0, "y": 78.5, "vx": 10.0, "vy": 0.0},  # 前方右侧慢车
                    {"x": 285.0, "y": 75.0, "vx": 32.0, "vy": 0.0}   # 后方快车
                ]
            }
        }
    ]
    
    # 运行测试场景
    for i, scenario in enumerate(test_scenarios):
        print(f"\n📋 场景 {i+1}: {scenario['name']}")
        print("-" * 40)
        
        # 生成集成建议
        result = await advisor.generate_integrated_advice(scenario["vehicle_data"])
        
        # 展示结果
        print(f"🎯 综合风险等级: {result['risk_analysis']['overall_risk_level']}")
        print(f"📊 风险评分: {result['risk_analysis']['overall_risk_score']:.2f}")
        
        llm_rec = result.get("llm_recommendation", {})
        print(f"💡 LLM建议: {llm_rec.get('message', 'N/A')}")
        print(f"⚡ 紧急程度: {llm_rec.get('urgency', 'N/A')}")
        
        # 显示优先行动
        actions = result.get("prioritized_actions", [])
        print(f"🛠️ 优先行动:")
        for action in actions[:3]:  # 显示前3个
            print(f"   {action['priority']}. {action['action']} ({action['urgency']})")
        
        # 性能指标
        perf = result.get("performance_metrics", {})
        print(f"⏱️ 处理时间: {perf.get('total_time_ms', 0):.1f}ms")
        
        await asyncio.sleep(1.5)
    
    # 显示系统统计
    print(f"\n📊 系统集成统计")
    print("-" * 40)
    stats = advisor.get_integration_stats()
    
    comp_status = stats["component_status"]
    print(f"组件状态:")
    print(f"  NC Field: {'✅' if comp_status['nc_field_available'] else '❌'}")
    print(f"  传统风险: {'✅' if comp_status['traditional_risk_available'] else '❌'}")
    print(f"  LLM建议: {'✅' if comp_status['llm_advisory_available'] else '❌'}")
    
    perf_stats = stats["performance_stats"]
    print(f"\n性能表现:")
    print(f"  成功率: {perf_stats['success_rate']:.1%}")
    print(f"  平均总时间: {perf_stats['avg_total_time_ms']:.1f}ms")
    print(f"  集成健康度: {stats['integration_health']}")

if __name__ == "__main__":
    asyncio.run(demo_integrated_llm_advisor())
