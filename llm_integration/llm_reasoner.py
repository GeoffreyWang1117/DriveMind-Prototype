"""
LLM推理器 - DriveMind项目
LLM Reasoner for Knowledge-enhanced Decision Making

集成大语言模型进行上下文推理和决策生成
"""

import json
import asyncio
from typing import Dict, List, Optional, Any, Union
from pathlib import Path
from datetime import datetime
import numpy as np

# LLM API相关导入（根据实际使用的模型调整）
try:
    import openai
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False
    print("⚠️  OpenAI库未安装，将使用模拟LLM响应")

class LLMReasoner:
    """
    LLM推理器
    
    功能：
    1. 链式推理(Chain-of-Thought)
    2. 场景理解和风险评估
    3. 决策生成和安全验证
    4. 知识增强的上下文分析
    """
    
    def __init__(self, model_name: str = "gpt-4", api_key: Optional[str] = None):
        """
        初始化LLM推理器
        
        Args:
            model_name: 模型名称
            api_key: API密钥
        """
        self.model_name = model_name
        self.api_key = api_key
        
        # 初始化LLM客户端
        if HAS_OPENAI and api_key:
            openai.api_key = api_key
            self.llm_available = True
            print(f"✅ LLM已初始化: {model_name}")
        else:
            self.llm_available = False
            print("⚠️  LLM不可用，将使用模拟响应")
        
        # 推理模板
        self.reasoning_templates = {
            'scenario_analysis': """
作为自动驾驶安全专家，请分析以下驾驶场景：

场景描述：{scenario_description}

请按照以下步骤进行分析：
1. 场景理解：描述当前交通环境和关键要素
2. 风险识别：识别潜在的安全风险和威胁
3. 行为预测：预测其他交通参与者的可能行为
4. 决策建议：提供安全的驾驶策略

请以结构化的方式回答，确保分析全面且实用。
""",
            
            'risk_assessment': """
基于以下数据，评估当前驾驶场景的风险等级：

车辆状态：{vehicle_state}
周围环境：{environment_context}
运动特征：{motion_features}

请从以下维度评估风险：
1. 碰撞风险 (0-1)
2. 轨迹冲突风险 (0-1)  
3. 速度适应性风险 (0-1)
4. 环境复杂度风险 (0-1)

最终给出综合风险等级：低/中/高，并说明主要风险因素。
""",
            
            'decision_making': """
作为自动驾驶决策系统，基于以下信息制定驾驶决策：

当前状态：{current_state}
风险评估：{risk_assessment}
可选动作：{available_actions}
安全约束：{safety_constraints}

请使用链式推理（Chain-of-Thought）方法：
1. 思考：分析当前情况的关键因素
2. 推理：评估每个可选动作的利弊
3. 验证：检查决策是否满足安全约束
4. 决策：选择最优的行动方案

输出格式：
- 推荐动作：[具体动作]
- 置信度：[0-1]
- 理由：[详细说明]
- 备选方案：[次优选择]
""",
            
            'safety_verification': """
请验证以下驾驶决策的安全性：

拟定决策：{proposed_decision}
当前场景：{scenario_context}
安全标准：{safety_standards}

验证清单：
1. 是否违反交通规则？
2. 是否存在碰撞风险？
3. 是否考虑了其他道路使用者？
4. 是否有应急预案？
5. 是否符合保守驾驶原则？

请给出验证结果：通过/需要修改/拒绝，并提供具体建议。
"""
        }
        
        # 知识库模板
        self.knowledge_base = {
            'traffic_rules': {
                'highway': [
                    "高速公路最低速度限制通常为60km/h",
                    "变道时需要确保安全距离大于3秒车距",
                    "超车应从左侧进行，完成后及时回到右侧车道"
                ],
                'intersection': [
                    "通过信号灯路口时需要观察信号状态",
                    "左转时需要让行对向直行车辆",
                    "右转时需要注意避让行人和非机动车"
                ],
                'roundabout': [
                    "进入环岛前必须让行环岛内车辆",
                    "在环岛内应保持右侧行驶",
                    "离开环岛时需要提前打转向灯"
                ]
            },
            'safety_principles': [
                "始终保持安全跟车距离",
                "预测其他道路使用者的行为",
                "在不确定情况下选择保守策略",
                "持续监控周围环境变化",
                "准备应急制动和避让方案"
            ],
            'risk_factors': {
                'environmental': ["恶劣天气", "能见度不良", "路面湿滑"],
                'traffic': ["交通拥堵", "车流密度高", "车速差异大"],
                'behavioral': ["急刹车", "频繁变道", "超速行驶", "跟车过近"]
            }
        }
    
    async def analyze_scenario(self, scenario_data: Dict) -> Dict:
        """
        分析驾驶场景
        
        Args:
            scenario_data: 场景数据字典
            
        Returns:
            分析结果字典
        """
        print("🧠 开始LLM场景分析...")
        
        # 构建场景描述
        scenario_description = self._build_scenario_description(scenario_data)
        
        # 准备推理提示
        prompt = self.reasoning_templates['scenario_analysis'].format(
            scenario_description=scenario_description
        )
        
        # 调用LLM进行推理
        llm_response = await self._call_llm(prompt)
        
        # 解析响应
        analysis_result = self._parse_scenario_analysis(llm_response, scenario_data)
        
        print("  ✅ 场景分析完成")
        return analysis_result
    
    async def assess_risk_with_llm(self, scenario_data: Dict, 
                                  traditional_risk: Dict) -> Dict:
        """
        使用LLM进行风险评估
        
        Args:
            scenario_data: 场景数据
            traditional_risk: 传统风险评估结果
            
        Returns:
            LLM增强的风险评估结果
        """
        print("🔍 开始LLM风险评估...")
        
        # 构建输入上下文
        vehicle_state = self._extract_vehicle_state(scenario_data)
        environment_context = self._extract_environment_context(scenario_data)
        motion_features = self._extract_motion_features(scenario_data)
        
        # 准备风险评估提示
        prompt = self.reasoning_templates['risk_assessment'].format(
            vehicle_state=vehicle_state,
            environment_context=environment_context,
            motion_features=motion_features
        )
        
        # 调用LLM
        llm_response = await self._call_llm(prompt)
        
        # 融合传统风险评估和LLM评估
        enhanced_risk = self._fuse_risk_assessments(traditional_risk, llm_response)
        
        print("  ✅ LLM风险评估完成")
        return enhanced_risk
    
    async def make_decision(self, scenario_data: Dict, 
                           risk_assessment: Dict) -> Dict:
        """
        生成驾驶决策
        
        Args:
            scenario_data: 场景数据
            risk_assessment: 风险评估结果
            
        Returns:
            决策结果字典
        """
        print("🎯 开始LLM决策生成...")
        
        # 构建决策上下文
        current_state = self._build_current_state(scenario_data)
        available_actions = self._generate_available_actions(scenario_data)
        safety_constraints = self._define_safety_constraints(scenario_data, risk_assessment)
        
        # 准备决策提示
        prompt = self.reasoning_templates['decision_making'].format(
            current_state=current_state,
            risk_assessment=risk_assessment,
            available_actions=available_actions,
            safety_constraints=safety_constraints
        )
        
        # 调用LLM进行决策推理
        llm_response = await self._call_llm(prompt)
        
        # 解析决策结果
        decision_result = self._parse_decision_response(llm_response)
        
        # 安全验证
        verified_decision = await self._verify_decision_safety(decision_result, scenario_data)
        
        print("  ✅ LLM决策生成完成")
        return verified_decision
    
    async def _verify_decision_safety(self, decision: Dict, 
                                    scenario_data: Dict) -> Dict:
        """验证决策安全性"""
        print("  🔒 进行安全验证...")
        
        # 构建验证上下文
        proposed_decision = decision.get('recommended_action', '')
        scenario_context = self._build_scenario_description(scenario_data)
        safety_standards = self._get_safety_standards(scenario_data)
        
        # 准备验证提示
        prompt = self.reasoning_templates['safety_verification'].format(
            proposed_decision=proposed_decision,
            scenario_context=scenario_context,
            safety_standards=safety_standards
        )
        
        # 调用LLM进行安全验证
        verification_response = await self._call_llm(prompt)
        
        # 解析验证结果
        verification_result = self._parse_verification_response(verification_response)
        
        # 更新决策结果
        decision['safety_verification'] = verification_result
        decision['is_safe'] = verification_result.get('status', 'rejected') == 'approved'
        
        return decision
    
    async def _call_llm(self, prompt: str) -> str:
        """调用LLM API"""
        if self.llm_available and HAS_OPENAI:
            try:
                response = await openai.ChatCompletion.acreate(
                    model=self.model_name,
                    messages=[
                        {"role": "system", "content": "你是一个专业的自动驾驶安全专家。"},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.1,  # 低温度确保一致性
                    max_tokens=1000
                )
                return response.choices[0].message.content
            except Exception as e:
                print(f"⚠️  LLM API调用失败: {e}")
                return self._generate_mock_response(prompt)
        else:
            return self._generate_mock_response(prompt)
    
    def _generate_mock_response(self, prompt: str) -> str:
        """生成模拟LLM响应"""
        if "场景分析" in prompt or "scenario_analysis" in prompt:
            return """
1. 场景理解：当前为高速公路跟车场景，自车跟随前车正常行驶。
2. 风险识别：距离前车较近，存在轻微追尾风险；周围有其他车辆变道。
3. 行为预测：前车可能继续保持当前速度；左侧车辆可能变道。
4. 决策建议：保持安全跟车距离，注意左侧车辆动态，准备减速。
"""
        elif "风险评估" in prompt or "risk_assessment" in prompt:
            return """
1. 碰撞风险: 0.3 (距离较近但在安全范围内)
2. 轨迹冲突风险: 0.2 (周围车辆变道可能)
3. 速度适应性风险: 0.1 (速度适中)
4. 环境复杂度风险: 0.4 (多车环境)

综合风险等级：中等
主要风险因素：跟车距离、周围车辆变道
"""
        elif "决策制定" in prompt or "decision_making" in prompt:
            return """
- 推荐动作：保持当前车道，适当减速增加跟车距离
- 置信度：0.85
- 理由：当前跟车距离略显不足，适当减速可提高安全性
- 备选方案：变道超车（如果左侧安全）
"""
        elif "安全验证" in prompt or "safety_verification" in prompt:
            return """
验证结果：通过
1. 交通规则：符合
2. 碰撞风险：可接受
3. 其他道路使用者：已考虑
4. 应急预案：具备
5. 保守原则：符合

建议：可以执行该决策
"""
        else:
            return "模拟LLM响应：分析完成，建议采取保守驾驶策略。"
    
    def _build_scenario_description(self, scenario_data: Dict) -> str:
        """构建场景描述"""
        description_parts = []
        
        # 基础信息
        if 'ego_vehicle' in scenario_data:
            ego = scenario_data['ego_vehicle']
            description_parts.append(f"自车ID {ego.get('id', 'unknown')}，")
            description_parts.append(f"当前位置 ({ego.get('position', [0, 0])[0]:.1f}, {ego.get('position', [0, 0])[1]:.1f})，")
            description_parts.append(f"速度 {ego.get('speed', 0)*3.6:.1f} km/h")
        
        # 环境信息
        if 'environment' in scenario_data:
            env = scenario_data['environment']
            description_parts.append(f"，周围有 {env.get('vehicle_count', 0)} 辆车，")
            description_parts.append(f"最近车辆距离 {env.get('closest_distance', float('inf')):.1f} 米")
        
        # 风险信息
        if 'risk_level' in scenario_data:
            description_parts.append(f"，当前风险等级：{scenario_data['risk_level']}")
        
        return "".join(description_parts)
    
    def _extract_vehicle_state(self, scenario_data: Dict) -> str:
        """提取车辆状态信息"""
        if 'ego_vehicle' in scenario_data:
            ego = scenario_data['ego_vehicle']
            return f"位置: {ego.get('position', [0, 0])}, 速度: {ego.get('speed', 0):.1f} m/s, 行为: {ego.get('behavior', 'unknown')}"
        return "车辆状态信息不可用"
    
    def _extract_environment_context(self, scenario_data: Dict) -> str:
        """提取环境上下文"""
        if 'environment' in scenario_data:
            env = scenario_data['environment']
            return f"车辆数量: {env.get('vehicle_count', 0)}, 最近距离: {env.get('closest_distance', 0):.1f}m, 冲突数: {env.get('potential_conflicts', 0)}"
        return "环境信息不可用"
    
    def _extract_motion_features(self, scenario_data: Dict) -> str:
        """提取运动特征"""
        if 'motion_features' in scenario_data:
            motion = scenario_data['motion_features']
            features = []
            if motion.get('is_accelerating', False):
                features.append("加速")
            if motion.get('is_braking', False):
                features.append("制动")
            if motion.get('is_turning', False):
                features.append("转向")
            return f"运动状态: {', '.join(features) if features else '正常行驶'}"
        return "运动特征不可用"
    
    def _build_current_state(self, scenario_data: Dict) -> str:
        """构建当前状态描述"""
        return self._build_scenario_description(scenario_data)
    
    def _generate_available_actions(self, scenario_data: Dict) -> str:
        """生成可选动作"""
        actions = [
            "保持当前速度和车道",
            "减速",
            "加速", 
            "变左车道",
            "变右车道",
            "紧急制动"
        ]
        
        # 根据场景类型过滤动作
        scenario_type = scenario_data.get('scenario_type', 'unknown')
        if scenario_type == 'intersection':
            actions.extend(["左转", "右转", "直行"])
        elif scenario_type == 'roundabout':
            actions.extend(["进入环岛", "离开环岛", "环岛内行驶"])
        
        return ", ".join(actions)
    
    def _define_safety_constraints(self, scenario_data: Dict, 
                                  risk_assessment: Dict) -> str:
        """定义安全约束"""
        constraints = [
            "保持最小安全跟车距离",
            "遵守速度限制",
            "避免急剧操作",
            "确保车道变更安全"
        ]
        
        # 根据风险等级添加额外约束
        risk_level = risk_assessment.get('risk_level', 'low')
        if risk_level == 'high':
            constraints.extend([
                "禁止激进驾驶行为",
                "优先选择保守策略",
                "准备紧急避让"
            ])
        
        return "; ".join(constraints)
    
    def _get_safety_standards(self, scenario_data: Dict) -> str:
        """获取安全标准"""
        scenario_type = scenario_data.get('dataset_type', 'highway')
        
        if scenario_type in self.knowledge_base['traffic_rules']:
            rules = self.knowledge_base['traffic_rules'][scenario_type]
            return "; ".join(rules)
        
        return "; ".join(self.knowledge_base['safety_principles'])
    
    def _parse_scenario_analysis(self, llm_response: str, 
                                scenario_data: Dict) -> Dict:
        """解析场景分析响应"""
        analysis = {
            'scenario_understanding': '',
            'risk_identification': '',
            'behavior_prediction': '',
            'decision_recommendation': '',
            'raw_response': llm_response,
            'timestamp': datetime.now().isoformat()
        }
        
        # 简单的文本解析（可以使用更复杂的NLP方法）
        lines = llm_response.split('\n')
        current_section = None
        
        for line in lines:
            line = line.strip()
            if '场景理解' in line or 'scenario understanding' in line.lower():
                current_section = 'scenario_understanding'
            elif '风险识别' in line or 'risk identification' in line.lower():
                current_section = 'risk_identification'
            elif '行为预测' in line or 'behavior prediction' in line.lower():
                current_section = 'behavior_prediction'
            elif '决策建议' in line or 'decision recommendation' in line.lower():
                current_section = 'decision_recommendation'
            elif current_section and line:
                analysis[current_section] += line + ' '
        
        return analysis
    
    def _fuse_risk_assessments(self, traditional_risk: Dict, 
                              llm_response: str) -> Dict:
        """融合传统风险评估和LLM评估"""
        # 提取LLM风险评分
        llm_risk_scores = self._extract_risk_scores(llm_response)
        
        # 融合策略：加权平均
        fused_risk = {
            'traditional_risk': traditional_risk.get('overall_risk', 0.0),
            'llm_risk_scores': llm_risk_scores,
            'fused_score': 0.0,
            'confidence': 0.8,
            'explanation': llm_response
        }
        
        # 计算融合风险分数
        traditional_score = traditional_risk.get('overall_risk', 0.0)
        llm_overall = np.mean(list(llm_risk_scores.values())) if llm_risk_scores else 0.0
        
        # 加权融合 (传统方法70%，LLM 30%)
        fused_risk['fused_score'] = 0.7 * traditional_score + 0.3 * llm_overall
        
        # 确定最终风险等级
        if fused_risk['fused_score'] > 0.7:
            fused_risk['level'] = 'high'
        elif fused_risk['fused_score'] > 0.3:
            fused_risk['level'] = 'medium'
        else:
            fused_risk['level'] = 'low'
        
        return fused_risk
    
    def _extract_risk_scores(self, llm_response: str) -> Dict[str, float]:
        """从LLM响应中提取风险分数"""
        risk_scores = {}
        
        # 使用正则表达式提取数值
        import re
        
        # 查找形如 "碰撞风险: 0.3" 的模式
        patterns = [
            r'碰撞风险.*?(\d+\.?\d*)',
            r'轨迹冲突风险.*?(\d+\.?\d*)',
            r'速度适应性风险.*?(\d+\.?\d*)',
            r'环境复杂度风险.*?(\d+\.?\d*)'
        ]
        
        risk_types = ['collision', 'trajectory_conflict', 'speed_adaptation', 'environment_complexity']
        
        for i, pattern in enumerate(patterns):
            match = re.search(pattern, llm_response)
            if match:
                try:
                    score = float(match.group(1))
                    risk_scores[risk_types[i]] = min(1.0, max(0.0, score))  # 限制在0-1范围
                except ValueError:
                    risk_scores[risk_types[i]] = 0.0
            else:
                risk_scores[risk_types[i]] = 0.0
        
        return risk_scores
    
    def _parse_decision_response(self, llm_response: str) -> Dict:
        """解析决策响应"""
        decision = {
            'recommended_action': '',
            'confidence': 0.0,
            'reasoning': '',
            'alternative_actions': [],
            'raw_response': llm_response,
            'timestamp': datetime.now().isoformat()
        }
        
        # 解析结构化响应
        lines = llm_response.split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('推荐动作') or line.startswith('- 推荐动作'):
                decision['recommended_action'] = line.split('：')[-1].strip()
            elif line.startswith('置信度') or line.startswith('- 置信度'):
                try:
                    confidence_str = line.split('：')[-1].strip()
                    decision['confidence'] = float(confidence_str)
                except (ValueError, IndexError):
                    decision['confidence'] = 0.5
            elif line.startswith('理由') or line.startswith('- 理由'):
                decision['reasoning'] = line.split('：')[-1].strip()
            elif line.startswith('备选方案') or line.startswith('- 备选方案'):
                alternatives = line.split('：')[-1].strip()
                decision['alternative_actions'] = [alternatives] if alternatives else []
        
        return decision
    
    def _parse_verification_response(self, verification_response: str) -> Dict:
        """解析安全验证响应"""
        verification = {
            'status': 'pending',  # approved, needs_modification, rejected
            'checklist_results': {},
            'recommendations': [],
            'raw_response': verification_response
        }
        
        # 解析验证状态
        if '通过' in verification_response or 'approved' in verification_response.lower():
            verification['status'] = 'approved'
        elif '需要修改' in verification_response or 'needs modification' in verification_response.lower():
            verification['status'] = 'needs_modification'
        elif '拒绝' in verification_response or 'rejected' in verification_response.lower():
            verification['status'] = 'rejected'
        
        return verification


def main():
    """测试函数"""
    print("🧪 测试LLM推理器...")
    
    # 创建测试场景数据
    test_scenario = {
        'ego_vehicle': {
            'id': 1,
            'position': [50.0, 5.0],
            'speed': 20.0,
            'behavior': 'car_following'
        },
        'environment': {
            'vehicle_count': 3,
            'closest_distance': 25.0,
            'potential_conflicts': 1
        },
        'motion_features': {
            'is_accelerating': False,
            'is_braking': False,
            'is_turning': False
        },
        'scenario_type': 'highway',
        'risk_level': 'medium'
    }
    
    # 模拟传统风险评估结果
    traditional_risk = {
        'overall_risk': 0.4,
        'risk_level': 'medium'
    }
    
    # 初始化LLM推理器
    reasoner = LLMReasoner()
    
    # 测试异步函数需要事件循环
    async def test_llm_reasoning():
        print("\n🔍 测试场景分析...")
        analysis = await reasoner.analyze_scenario(test_scenario)
        print(f"分析结果: {analysis['scenario_understanding'][:100]}...")
        
        print("\n🎯 测试风险评估...")
        risk_assessment = await reasoner.assess_risk_with_llm(test_scenario, traditional_risk)
        print(f"融合风险等级: {risk_assessment['level']}")
        print(f"融合风险分数: {risk_assessment['fused_score']:.3f}")
        
        print("\n🚗 测试决策生成...")
        decision = await reasoner.make_decision(test_scenario, risk_assessment)
        print(f"推荐动作: {decision['recommended_action']}")
        print(f"置信度: {decision['confidence']}")
        print(f"安全验证: {'通过' if decision['is_safe'] else '未通过'}")
    
    # 运行测试
    try:
        import asyncio
        asyncio.run(test_llm_reasoning())
    except Exception as e:
        print(f"❌ 测试失败: {e}")


if __name__ == "__main__":
    main()
