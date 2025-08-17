# 🤖 LLM实时建议系统开发方案
# Real-time LLM Advisory System Development Plan

## 🎯 项目背景分析

### 现有技术栈评估
```
✅ 已有能力:
├── NC Field风险场模型 - 提供量化风险评估
├── 传统风险评估 - 基于TTC、距离等指标
├── 实时推理服务 - 支持异步处理
├── 基础LLM集成 - 支持OpenAI和Ollama
└── 可视化系统 - 完整的数据展示

❌ 缺失能力:
├── 实时LLM建议生成 - 缺乏实时性优化
├── 上下文感知推理 - 缺乏历史数据融合
├── 多模态理解 - 缺乏视觉+文本融合
├── 个性化建议 - 缺乏用户习惯学习
└── 安全验证机制 - 缺乏LLM输出验证
```

### 🚀 核心发展机会
1. **数据优势**: 已有NC Field量化风险数据作为高质量输入
2. **技术基础**: 实时推理框架已建立，可直接扩展
3. **应用场景**: 自动驾驶需要实时、准确、可解释的建议
4. **商业价值**: LLM+风险场融合是前沿技术方向

## 🏗️ LLM实时建议系统架构

### 系统整体架构
```
┌─────────────────────────────────────────────────────────────┐
│                   🧠 LLM实时建议系统                         │
├─────────────────────────────────────────────────────────────┤
│  📊 数据融合层                                              │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐            │
│  │ NC Field    │ │ 传统风险    │ │ 环境感知    │            │
│  │ 风险数据    │ │ 评估数据    │ │ 数据        │            │
│  └─────────────┘ └─────────────┘ └─────────────┘            │
│           │              │              │                   │
│           └──────────────┼──────────────┘                   │
│                          │                                  │
│  🤖 LLM推理层                                               │
│  ┌─────────────────────────────────────────────────────────┐│
│  │ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐        ││
│  │ │ 上下文理解  │ │ 风险解释    │ │ 决策建议    │        ││
│  │ │ 模块        │ │ 模块        │ │ 生成模块    │        ││
│  │ └─────────────┘ └─────────────┘ └─────────────┘        ││
│  │ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐        ││
│  │ │ 安全验证    │ │ 个性化      │ │ 多模态      │        ││
│  │ │ 模块        │ │ 适配模块    │ │ 融合模块    │        ││
│  │ └─────────────┘ └─────────────┘ └─────────────┘        ││
│  └─────────────────────────────────────────────────────────┘│
│           │              │              │                   │
│  ⚡ 实时优化层                                               │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐            │
│  │ 缓存系统    │ │ 并行处理    │ │ 优先级      │            │
│  │             │ │ 引擎        │ │ 调度器      │            │
│  └─────────────┘ └─────────────┘ └─────────────┘            │
│           │              │              │                   │
│  📤 输出交付层                                              │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐            │
│  │ 语音建议    │ │ 文本建议    │ │ 视觉提示    │            │
│  │ 生成        │ │ 生成        │ │ 生成        │            │
│  └─────────────┘ └─────────────┘ └─────────────┘            │
└─────────────────────────────────────────────────────────────┘
```

### 核心技术模块

#### 1. 📊 智能数据融合器
```python
class IntelligentDataFusion:
    """智能数据融合器 - 整合多源数据为LLM可理解格式"""
    
    def __init__(self):
        self.nc_field_processor = NCFieldProcessor()
        self.traditional_risk_processor = TraditionalRiskProcessor()
        self.context_builder = ContextBuilder()
    
    def fuse_real_time_data(self, 
                           nc_field_data: Dict,
                           traditional_risk: Dict,
                           vehicle_state: Dict,
                           environment: Dict) -> Dict:
        """融合实时数据"""
        
        # NC Field风险场数据处理
        risk_field_summary = self.nc_field_processor.summarize_risk_field(
            nc_field_data
        )
        
        # 传统风险指标整合
        traditional_summary = self.traditional_risk_processor.extract_key_metrics(
            traditional_risk
        )
        
        # 构建上下文信息
        driving_context = self.context_builder.build_context(
            vehicle_state, environment
        )
        
        # 生成LLM友好的数据格式
        fused_data = {
            "risk_analysis": {
                "nc_field_risk": risk_field_summary["overall_risk"],
                "risk_hotspots": risk_field_summary["hotspot_locations"],
                "risk_gradient": risk_field_summary["risk_gradient_direction"],
                "traditional_ttc": traditional_summary["min_ttc"],
                "collision_probability": traditional_summary["collision_prob"],
                "safety_margin": traditional_summary["safety_margin"]
            },
            "driving_context": {
                "current_speed": vehicle_state["speed"],
                "lane_position": vehicle_state["lane_id"],
                "nearby_vehicles": driving_context["vehicle_count"],
                "weather_condition": environment.get("weather", "clear"),
                "road_type": environment.get("road_type", "highway"),
                "traffic_density": driving_context["traffic_density"]
            },
            "temporal_context": {
                "time_of_day": environment.get("time", "day"),
                "traffic_flow": driving_context["traffic_flow_status"],
                "historical_risk_trend": self._get_risk_trend()
            }
        }
        
        return fused_data
```

#### 2. 🧠 多层次LLM推理引擎
```python
class MultiLayerLLMReasoner:
    """多层次LLM推理引擎"""
    
    def __init__(self):
        self.context_understander = ContextUnderstandingLLM()
        self.risk_explainer = RiskExplanationLLM()
        self.decision_advisor = DecisionAdvisoryLLM()
        self.safety_validator = SafetyValidationLLM()
    
    async def generate_real_time_advice(self, 
                                      fused_data: Dict,
                                      user_profile: Dict) -> Dict:
        """生成实时建议"""
        
        # 第1层: 上下文理解
        context_analysis = await self.context_understander.analyze_situation(
            fused_data, user_profile
        )
        
        # 第2层: 风险解释
        risk_explanation = await self.risk_explainer.explain_risk_factors(
            fused_data["risk_analysis"], context_analysis
        )
        
        # 第3层: 决策建议生成
        decision_advice = await self.decision_advisor.generate_recommendations(
            fused_data, context_analysis, risk_explanation
        )
        
        # 第4层: 安全验证
        validated_advice = await self.safety_validator.validate_safety(
            decision_advice, fused_data["risk_analysis"]
        )
        
        return {
            "situation_understanding": context_analysis,
            "risk_explanation": risk_explanation,
            "recommendations": validated_advice,
            "confidence_level": self._calculate_confidence(validated_advice),
            "urgency_level": self._calculate_urgency(fused_data),
            "reasoning_chain": self._build_reasoning_chain(
                context_analysis, risk_explanation, validated_advice
            )
        }
```

#### 3. ⚡ 实时性能优化器
```python
class RealTimeOptimizer:
    """实时性能优化器"""
    
    def __init__(self):
        self.response_cache = ResponseCache()
        self.parallel_processor = ParallelProcessor()
        self.priority_scheduler = PriorityScheduler()
        
        # 性能目标
        self.target_latency = 200  # ms
        self.max_latency = 500     # ms
    
    async def optimized_inference(self, 
                                request: Dict,
                                priority: int = 1) -> Dict:
        """优化的推理流程"""
        
        start_time = time.time()
        
        # 1. 缓存检查
        cache_result = self.response_cache.check_similar_scenario(request)
        if cache_result and cache_result["confidence"] > 0.8:
            return self._adapt_cached_response(cache_result, request)
        
        # 2. 并行处理
        tasks = [
            self._quick_risk_assessment(request),
            self._context_analysis(request),
            self._generate_base_recommendations(request)
        ]
        
        results = await asyncio.gather(*tasks)
        
        # 3. 智能合并
        merged_result = self._intelligent_merge(results)
        
        # 4. 性能监控
        elapsed_time = (time.time() - start_time) * 1000
        if elapsed_time > self.target_latency:
            self._adjust_performance_strategy(elapsed_time)
        
        return merged_result
```

## 🛠️ 具体实现方案

### Phase 1: 基础LLM建议系统 (2周)

#### 实现目标
- ✅ 基于NC Field数据的风险解释
- ✅ 简单的驾驶建议生成
- ✅ 基础实时性优化

<function_calls>
<invoke name="create_file">
<parameter name="content">#!/usr/bin/env python3
"""
实时LLM建议系统 - Phase 1实现
Real-time LLM Advisory System - Phase 1 Implementation

基于NC Field风险数据的智能驾驶建议系统
"""

import asyncio
import time
import json
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import logging

# 基础导入
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

class AdviceUrgency(Enum):
    """建议紧急程度"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AdviceType(Enum):
    """建议类型"""
    SPEED_CONTROL = "speed_control"
    LANE_CHANGE = "lane_change"
    FOLLOWING_DISTANCE = "following_distance"
    GENERAL_AWARENESS = "general_awareness"
    EMERGENCY_ACTION = "emergency_action"

@dataclass
class DrivingAdvice:
    """驾驶建议数据结构"""
    advice_id: str
    urgency: AdviceUrgency
    advice_type: AdviceType
    title: str
    message: str
    reasoning: str
    confidence: float
    timestamp: float
    risk_level: float
    suggested_actions: List[str]
    technical_details: Dict[str, Any]

class NCFieldDataProcessor:
    """NC Field数据处理器"""
    
    def __init__(self):
        self.risk_thresholds = {
            "low": 0.3,
            "medium": 0.6,
            "high": 0.8,
            "critical": 0.9
        }
    
    def process_nc_field_data(self, nc_field_data: Dict) -> Dict:
        """处理NC Field风险数据"""
        
        # 提取关键风险指标
        max_risk = nc_field_data.get("max_risk", 0.0)
        mean_risk = nc_field_data.get("mean_risk", 0.0)
        risk_variance = nc_field_data.get("risk_variance", 0.0)
        
        # 风险热点分析
        hotspots = self._identify_risk_hotspots(nc_field_data)
        
        # 风险趋势分析
        risk_trend = self._analyze_risk_trend(nc_field_data)
        
        # 空间风险分布
        spatial_analysis = self._analyze_spatial_distribution(nc_field_data)
        
        processed_data = {
            "risk_metrics": {
                "max_risk": max_risk,
                "mean_risk": mean_risk,
                "risk_variance": risk_variance,
                "risk_level": self._categorize_risk_level(max_risk)
            },
            "hotspot_analysis": hotspots,
            "trend_analysis": risk_trend,
            "spatial_analysis": spatial_analysis,
            "interpretation": self._interpret_risk_pattern(
                max_risk, mean_risk, risk_variance, hotspots
            )
        }
        
        return processed_data
    
    def _identify_risk_hotspots(self, nc_field_data: Dict) -> List[Dict]:
        """识别风险热点区域"""
        hotspots = []
        
        # 模拟风险热点识别（实际需要根据风险场数据计算）
        risk_field = nc_field_data.get("risk_field", np.zeros((50, 50)))
        
        if isinstance(risk_field, np.ndarray):
            # 找到高风险区域
            high_risk_mask = risk_field > self.risk_thresholds["high"]
            if np.any(high_risk_mask):
                # 找到高风险区域的中心
                high_risk_indices = np.where(high_risk_mask)
                for i in range(min(3, len(high_risk_indices[0]))):  # 最多3个热点
                    y, x = high_risk_indices[0][i], high_risk_indices[1][i]
                    hotspots.append({
                        "location": {"x": float(x), "y": float(y)},
                        "risk_value": float(risk_field[y, x]),
                        "description": self._describe_hotspot_location(x, y)
                    })
        
        return hotspots
    
    def _analyze_risk_trend(self, nc_field_data: Dict) -> Dict:
        """分析风险趋势"""
        # 简化的趋势分析
        temporal_data = nc_field_data.get("temporal_risk", [])
        
        if len(temporal_data) > 1:
            recent_trend = "increasing" if temporal_data[-1] > temporal_data[-2] else "decreasing"
        else:
            recent_trend = "stable"
        
        return {
            "recent_trend": recent_trend,
            "trend_magnitude": abs(temporal_data[-1] - temporal_data[-2]) if len(temporal_data) > 1 else 0.0,
            "prediction": self._predict_future_risk(temporal_data)
        }
    
    def _analyze_spatial_distribution(self, nc_field_data: Dict) -> Dict:
        """分析空间风险分布"""
        return {
            "risk_concentration": "front_vehicle_proximity",  # 简化
            "safe_zones": ["left_lane", "increased_following_distance"],
            "danger_zones": ["current_position", "front_vehicle_vicinity"]
        }
    
    def _categorize_risk_level(self, max_risk: float) -> str:
        """分类风险等级"""
        if max_risk >= self.risk_thresholds["critical"]:
            return "critical"
        elif max_risk >= self.risk_thresholds["high"]:
            return "high"
        elif max_risk >= self.risk_thresholds["medium"]:
            return "medium"
        else:
            return "low"
    
    def _interpret_risk_pattern(self, max_risk: float, mean_risk: float, 
                              risk_variance: float, hotspots: List) -> str:
        """解释风险模式"""
        if max_risk > 0.8:
            return "检测到高风险驾驶环境，需要立即采取预防措施"
        elif len(hotspots) > 2:
            return "多个风险热点并存，建议提高警惕并考虑路径调整"
        elif risk_variance > 0.1:
            return "风险分布不均匀，部分区域存在较高风险"
        else:
            return "当前驾驶环境相对安全，保持正常驾驶即可"
    
    def _describe_hotspot_location(self, x: float, y: float) -> str:
        """描述热点位置"""
        if y < 25:  # 前方
            return "前方车辆附近"
        else:  # 后方
            return "后方车辆附近"
    
    def _predict_future_risk(self, temporal_data: List) -> str:
        """预测未来风险"""
        if not temporal_data:
            return "insufficient_data"
        
        if len(temporal_data) >= 3:
            if temporal_data[-1] > temporal_data[-2] > temporal_data[-3]:
                return "risk_increasing"
            elif temporal_data[-1] < temporal_data[-2] < temporal_data[-3]:
                return "risk_decreasing"
        
        return "risk_stable"

class LLMAdviceGenerator:
    """LLM建议生成器"""
    
    def __init__(self, ollama_url: str = "http://localhost:11434"):
        self.ollama_url = ollama_url
        self.model_name = "llama3:latest"
        self.ollama_available = self._check_ollama_availability()
        
        # 建议模板
        self.advice_templates = {
            AdviceType.SPEED_CONTROL: {
                "low": "建议保持当前速度，注意前方车辆动态",
                "medium": "建议适当调整速度，与前车保持安全距离",
                "high": "建议减速行驶，当前速度可能存在安全风险",
                "critical": "立即减速！检测到高风险碰撞可能性"
            },
            AdviceType.FOLLOWING_DISTANCE: {
                "low": "当前跟车距离适当，继续保持",
                "medium": "建议增加跟车距离，提高安全裕度",
                "high": "跟车距离过近，请立即增加安全距离",
                "critical": "紧急警告：跟车距离严重不足，立即采取行动"
            },
            AdviceType.GENERAL_AWARENESS: {
                "low": "当前驾驶环境良好，保持正常驾驶注意力",
                "medium": "建议提高注意力，周围存在潜在风险因素",
                "high": "高度警惕！多个风险因素并存",
                "critical": "极度危险情况，立即采取防御性驾驶措施"
            }
        }
    
    def _check_ollama_availability(self) -> bool:
        """检查Ollama可用性"""
        if not HAS_REQUESTS:
            return False
        
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=2)
            return response.status_code == 200
        except:
            return False
    
    async def generate_advice(self, 
                            processed_nc_data: Dict,
                            traditional_risk: Dict,
                            vehicle_state: Dict) -> DrivingAdvice:
        """生成驾驶建议"""
        
        # 分析风险等级
        risk_level = processed_nc_data["risk_metrics"]["risk_level"]
        max_risk = processed_nc_data["risk_metrics"]["max_risk"]
        
        # 确定建议类型和紧急程度
        advice_type, urgency = self._determine_advice_type_and_urgency(
            processed_nc_data, traditional_risk
        )
        
        # 生成基础建议
        if self.ollama_available:
            llm_advice = await self._generate_llm_advice(
                processed_nc_data, traditional_risk, vehicle_state
            )
        else:
            llm_advice = self._generate_template_advice(advice_type, risk_level)
        
        # 生成具体行动建议
        suggested_actions = self._generate_action_suggestions(
            processed_nc_data, traditional_risk, advice_type
        )
        
        # 构建完整建议
        advice = DrivingAdvice(
            advice_id=f"advice_{int(time.time() * 1000)}",
            urgency=urgency,
            advice_type=advice_type,
            title=self._generate_title(advice_type, urgency),
            message=llm_advice["message"],
            reasoning=llm_advice["reasoning"],
            confidence=llm_advice["confidence"],
            timestamp=time.time(),
            risk_level=max_risk,
            suggested_actions=suggested_actions,
            technical_details={
                "nc_field_analysis": processed_nc_data,
                "traditional_risk": traditional_risk,
                "vehicle_state": vehicle_state
            }
        )
        
        return advice
    
    def _determine_advice_type_and_urgency(self, 
                                         processed_nc_data: Dict,
                                         traditional_risk: Dict) -> Tuple[AdviceType, AdviceUrgency]:
        """确定建议类型和紧急程度"""
        
        risk_level = processed_nc_data["risk_metrics"]["risk_level"]
        ttc = traditional_risk.get("min_ttc", float("inf"))
        
        # 紧急程度判断
        if risk_level == "critical" or ttc < 2.0:
            urgency = AdviceUrgency.CRITICAL
        elif risk_level == "high" or ttc < 3.0:
            urgency = AdviceUrgency.HIGH
        elif risk_level == "medium":
            urgency = AdviceUrgency.MEDIUM
        else:
            urgency = AdviceUrgency.LOW
        
        # 建议类型判断
        hotspots = processed_nc_data.get("hotspot_analysis", [])
        if any("前方" in spot.get("description", "") for spot in hotspots):
            advice_type = AdviceType.FOLLOWING_DISTANCE
        elif processed_nc_data["risk_metrics"]["max_risk"] > 0.7:
            advice_type = AdviceType.SPEED_CONTROL
        else:
            advice_type = AdviceType.GENERAL_AWARENESS
        
        return advice_type, urgency
    
    async def _generate_llm_advice(self, 
                                 processed_nc_data: Dict,
                                 traditional_risk: Dict,
                                 vehicle_state: Dict) -> Dict:
        """使用LLM生成建议"""
        
        # 构建提示词
        prompt = self._build_advice_prompt(processed_nc_data, traditional_risk, vehicle_state)
        
        try:
            if HAS_REQUESTS:
                response = requests.post(
                    f"{self.ollama_url}/api/generate",
                    json={
                        "model": self.model_name,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.3,
                            "num_predict": 200
                        }
                    },
                    timeout=5
                )
                
                if response.status_code == 200:
                    result = response.json()
                    llm_response = result.get("response", "")
                    return self._parse_llm_response(llm_response)
                
        except Exception as e:
            print(f"LLM生成失败: {e}")
        
        # 降级到模板生成
        return self._generate_fallback_advice(processed_nc_data)
    
    def _build_advice_prompt(self, processed_nc_data: Dict, traditional_risk: Dict, vehicle_state: Dict) -> str:
        """构建LLM提示词"""
        
        risk_metrics = processed_nc_data["risk_metrics"]
        hotspots = processed_nc_data.get("hotspot_analysis", [])
        
        prompt = f"""你是一个专业的自动驾驶安全顾问。基于以下实时驾驶数据，为驾驶员提供简洁、实用的安全建议。

当前风险分析:
- 整体风险等级: {risk_metrics['risk_level']}
- 最大风险值: {risk_metrics['max_risk']:.2f}
- 平均风险值: {risk_metrics['mean_risk']:.2f}
- 风险热点数量: {len(hotspots)}

传统风险指标:
- 最小碰撞时间(TTC): {traditional_risk.get('min_ttc', 'N/A')}秒
- 安全裕度: {traditional_risk.get('safety_margin', 'N/A')}

车辆状态:
- 当前速度: {vehicle_state.get('speed', 'N/A')} km/h
- 车道位置: {vehicle_state.get('lane_id', 'N/A')}

请提供:
1. 一句话的核心建议 (20字以内)
2. 详细的安全建议 (50字以内)  
3. 建议的理由说明 (30字以内)

格式要求：
建议: [核心建议]
详情: [详细建议]
理由: [理由说明]
"""
        
        return prompt
    
    def _parse_llm_response(self, llm_response: str) -> Dict:
        """解析LLM响应"""
        
        lines = llm_response.strip().split('\n')
        
        advice_dict = {
            "message": "保持安全驾驶",
            "reasoning": "基于当前风险分析",
            "confidence": 0.7
        }
        
        for line in lines:
            if line.startswith("建议:"):
                advice_dict["message"] = line.replace("建议:", "").strip()
            elif line.startswith("详情:"):
                detail = line.replace("详情:", "").strip()
                if detail:
                    advice_dict["message"] += f" - {detail}"
            elif line.startswith("理由:"):
                advice_dict["reasoning"] = line.replace("理由:", "").strip()
        
        # 基于响应质量评估置信度
        if len(advice_dict["message"]) > 10 and len(advice_dict["reasoning"]) > 5:
            advice_dict["confidence"] = 0.9
        
        return advice_dict
    
    def _generate_template_advice(self, advice_type: AdviceType, risk_level: str) -> Dict:
        """生成模板建议"""
        
        template = self.advice_templates.get(advice_type, {})
        message = template.get(risk_level, "保持安全驾驶，注意周围环境")
        
        return {
            "message": message,
            "reasoning": f"基于{risk_level}风险等级的标准安全建议",
            "confidence": 0.8
        }
    
    def _generate_fallback_advice(self, processed_nc_data: Dict) -> Dict:
        """生成降级建议"""
        
        risk_level = processed_nc_data["risk_metrics"]["risk_level"]
        
        fallback_messages = {
            "critical": "立即采取紧急措施，当前存在高风险！",
            "high": "建议提高警惕，存在较高安全风险",
            "medium": "注意周围环境，适当调整驾驶策略",
            "low": "当前驾驶环境良好，保持正常行驶"
        }
        
        return {
            "message": fallback_messages.get(risk_level, "保持安全驾驶"),
            "reasoning": f"基于NC Field风险场分析的{risk_level}等级建议",
            "confidence": 0.6
        }
    
    def _generate_action_suggestions(self, 
                                   processed_nc_data: Dict,
                                   traditional_risk: Dict,
                                   advice_type: AdviceType) -> List[str]:
        """生成行动建议"""
        
        actions = []
        risk_level = processed_nc_data["risk_metrics"]["risk_level"]
        
        if advice_type == AdviceType.SPEED_CONTROL:
            if risk_level in ["high", "critical"]:
                actions.extend(["减速至安全速度", "增加反应时间"])
            else:
                actions.append("保持适当车速")
        
        elif advice_type == AdviceType.FOLLOWING_DISTANCE:
            if risk_level in ["high", "critical"]:
                actions.extend(["立即增加跟车距离", "准备紧急制动"])
            else:
                actions.append("保持安全跟车距离")
        
        elif advice_type == AdviceType.GENERAL_AWARENESS:
            actions.extend(["提高注意力", "观察周围车辆动态"])
            
        if traditional_risk.get("min_ttc", float("inf")) < 3.0:
            actions.append("准备避让机动")
        
        return actions
    
    def _generate_title(self, advice_type: AdviceType, urgency: AdviceUrgency) -> str:
        """生成建议标题"""
        
        urgency_prefix = {
            AdviceUrgency.CRITICAL: "🚨 紧急",
            AdviceUrgency.HIGH: "⚠️ 重要",
            AdviceUrgency.MEDIUM: "💡 建议",
            AdviceUrgency.LOW: "ℹ️ 提示"
        }
        
        type_desc = {
            AdviceType.SPEED_CONTROL: "速度调整",
            AdviceType.FOLLOWING_DISTANCE: "跟车距离",
            AdviceType.LANE_CHANGE: "变道建议",
            AdviceType.GENERAL_AWARENESS: "安全提醒",
            AdviceType.EMERGENCY_ACTION: "紧急行动"
        }
        
        return f"{urgency_prefix.get(urgency, '💡')} {type_desc.get(advice_type, '安全')}"

class RealTimeLLMAdvisorySystem:
    """实时LLM建议系统主类"""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        
        # 初始化组件
        self.nc_processor = NCFieldDataProcessor()
        self.llm_generator = LLMAdviceGenerator()
        
        # 性能监控
        self.stats = {
            "total_requests": 0,
            "successful_generations": 0,
            "average_latency": 0.0,
            "last_advice_time": 0.0
        }
        
        # 建议历史
        self.advice_history = []
        self.max_history_length = 100
        
        print("🤖 实时LLM建议系统初始化完成")
        print(f"   NC Field处理器: ✅")
        print(f"   LLM生成器: {'✅' if self.llm_generator.ollama_available else '⚠️ (降级模式)'}")
    
    async def generate_real_time_advice(self, 
                                      nc_field_data: Dict,
                                      traditional_risk: Dict,
                                      vehicle_state: Dict) -> DrivingAdvice:
        """生成实时驾驶建议"""
        
        start_time = time.time()
        self.stats["total_requests"] += 1
        
        try:
            # 1. 处理NC Field数据
            processed_nc_data = self.nc_processor.process_nc_field_data(nc_field_data)
            
            # 2. 生成LLM建议
            advice = await self.llm_generator.generate_advice(
                processed_nc_data, traditional_risk, vehicle_state
            )
            
            # 3. 更新统计信息
            processing_time = time.time() - start_time
            self._update_stats(processing_time, success=True)
            
            # 4. 保存到历史记录
            self._save_to_history(advice)
            
            print(f"✅ 生成建议完成 (耗时: {processing_time*1000:.1f}ms)")
            print(f"   建议: {advice.message}")
            print(f"   紧急程度: {advice.urgency.value}")
            
            return advice
            
        except Exception as e:
            processing_time = time.time() - start_time
            self._update_stats(processing_time, success=False)
            
            print(f"❌ 建议生成失败: {e}")
            
            # 返回降级建议
            return self._generate_emergency_fallback_advice(nc_field_data, traditional_risk)
    
    def _update_stats(self, processing_time: float, success: bool):
        """更新性能统计"""
        if success:
            self.stats["successful_generations"] += 1
        
        # 更新平均延迟 (指数移动平均)
        alpha = 0.1
        if self.stats["average_latency"] == 0:
            self.stats["average_latency"] = processing_time
        else:
            self.stats["average_latency"] = (
                alpha * processing_time + 
                (1 - alpha) * self.stats["average_latency"]
            )
        
        self.stats["last_advice_time"] = time.time()
    
    def _save_to_history(self, advice: DrivingAdvice):
        """保存建议到历史记录"""
        self.advice_history.append(advice)
        
        # 限制历史记录长度
        if len(self.advice_history) > self.max_history_length:
            self.advice_history.pop(0)
    
    def _generate_emergency_fallback_advice(self, 
                                          nc_field_data: Dict,
                                          traditional_risk: Dict) -> DrivingAdvice:
        """生成紧急降级建议"""
        
        max_risk = nc_field_data.get("max_risk", 0.0)
        
        if max_risk > 0.8:
            message = "系统检测到高风险情况，请立即采取预防措施"
            urgency = AdviceUrgency.CRITICAL
        elif max_risk > 0.5:
            message = "建议提高警惕，当前存在一定风险"
            urgency = AdviceUrgency.MEDIUM
        else:
            message = "保持正常驾驶，注意周围环境"
            urgency = AdviceUrgency.LOW
        
        return DrivingAdvice(
            advice_id=f"fallback_{int(time.time() * 1000)}",
            urgency=urgency,
            advice_type=AdviceType.GENERAL_AWARENESS,
            title="🛡️ 系统建议",
            message=message,
            reasoning="基于风险场数据的紧急降级建议",
            confidence=0.5,
            timestamp=time.time(),
            risk_level=max_risk,
            suggested_actions=["保持警惕", "准备应急措施"],
            technical_details={"fallback_mode": True}
        )
    
    def get_performance_stats(self) -> Dict:
        """获取性能统计"""
        success_rate = (
            self.stats["successful_generations"] / self.stats["total_requests"]
            if self.stats["total_requests"] > 0 else 0.0
        )
        
        return {
            "total_requests": self.stats["total_requests"],
            "success_rate": success_rate,
            "average_latency_ms": self.stats["average_latency"] * 1000,
            "advice_history_count": len(self.advice_history),
            "last_advice_time": self.stats["last_advice_time"]
        }
    
    def get_recent_advice_summary(self, count: int = 5) -> List[Dict]:
        """获取最近建议摘要"""
        recent_advice = self.advice_history[-count:] if self.advice_history else []
        
        return [
            {
                "timestamp": advice.timestamp,
                "urgency": advice.urgency.value,
                "type": advice.advice_type.value,
                "message": advice.message,
                "confidence": advice.confidence
            }
            for advice in recent_advice
        ]

# 演示和测试功能
async def demo_real_time_llm_advisory():
    """演示实时LLM建议系统"""
    
    print("🚀 启动实时LLM建议系统演示")
    print("=" * 50)
    
    # 创建系统实例
    advisory_system = RealTimeLLMAdvisorySystem()
    
    # 模拟NC Field数据
    test_scenarios = [
        {
            "name": "高风险跟车场景",
            "nc_field_data": {
                "max_risk": 0.85,
                "mean_risk": 0.45,
                "risk_variance": 0.15,
                "risk_field": np.random.random((50, 50)) * 0.85,
                "temporal_risk": [0.3, 0.5, 0.7, 0.85]
            },
            "traditional_risk": {
                "min_ttc": 1.8,
                "safety_margin": 0.2,
                "collision_prob": 0.75
            },
            "vehicle_state": {
                "speed": 80,
                "lane_id": 2
            }
        },
        {
            "name": "中等风险变道场景",
            "nc_field_data": {
                "max_risk": 0.55,
                "mean_risk": 0.25,
                "risk_variance": 0.08,
                "risk_field": np.random.random((50, 50)) * 0.55,
                "temporal_risk": [0.2, 0.3, 0.4, 0.55]
            },
            "traditional_risk": {
                "min_ttc": 4.2,
                "safety_margin": 0.6,
                "collision_prob": 0.25
            },
            "vehicle_state": {
                "speed": 65,
                "lane_id": 1
            }
        },
        {
            "name": "低风险正常驾驶",
            "nc_field_data": {
                "max_risk": 0.25,
                "mean_risk": 0.12,
                "risk_variance": 0.03,
                "risk_field": np.random.random((50, 50)) * 0.25,
                "temporal_risk": [0.15, 0.18, 0.20, 0.25]
            },
            "traditional_risk": {
                "min_ttc": 8.5,
                "safety_margin": 0.9,
                "collision_prob": 0.05
            },
            "vehicle_state": {
                "speed": 70,
                "lane_id": 2
            }
        }
    ]
    
    # 运行测试场景
    for i, scenario in enumerate(test_scenarios):
        print(f"\n📋 场景 {i+1}: {scenario['name']}")
        print("-" * 30)
        
        # 生成建议
        advice = await advisory_system.generate_real_time_advice(
            scenario["nc_field_data"],
            scenario["traditional_risk"],
            scenario["vehicle_state"]
        )
        
        # 展示结果
        print(f"🎯 {advice.title}")
        print(f"💬 建议: {advice.message}")
        print(f"🔍 理由: {advice.reasoning}")
        print(f"📊 置信度: {advice.confidence:.1%}")
        print(f"⚡ 紧急程度: {advice.urgency.value}")
        print(f"🛠️ 建议行动: {', '.join(advice.suggested_actions)}")
        
        # 短暂延迟模拟实时场景
        await asyncio.sleep(1)
    
    # 显示性能统计
    print(f"\n📊 系统性能统计")
    print("-" * 30)
    stats = advisory_system.get_performance_stats()
    print(f"总请求数: {stats['total_requests']}")
    print(f"成功率: {stats['success_rate']:.1%}")
    print(f"平均延迟: {stats['average_latency_ms']:.1f}ms")
    
    # 显示建议历史
    print(f"\n📝 最近建议摘要")
    print("-" * 30)
    recent_advice = advisory_system.get_recent_advice_summary()
    for advice in recent_advice:
        print(f"  {advice['urgency']:>8} | {advice['message'][:30]}")

if __name__ == "__main__":
    asyncio.run(demo_real_time_llm_advisory())
