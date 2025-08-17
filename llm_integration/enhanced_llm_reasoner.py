"""
增强的LLM推理器 - 支持OpenAI和Ollama本地推理
Enhanced LLM Reasoner with OpenAI and Ollama support
"""

import os
import json
import logging
import asyncio
import aiohttp
from typing import Dict, Any, List, Optional
from pathlib import Path

# 尝试加载环境变量
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("⚠️  python-dotenv未安装，将使用系统环境变量")

class EnhancedLLMReasoner:
    """增强的LLM推理器，支持多种后端"""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        
        # 从环境变量或配置加载设置
        self.openai_api_key = os.getenv('OPENAI_API_KEY') or self.config.get('openai_api_key')
        self.llm_provider = os.getenv('LLM_PROVIDER', 'ollama').lower()
        self.ollama_base_url = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
        self.ollama_model = os.getenv('OLLAMA_MODEL', 'llama3:latest')
        self.openai_model = os.getenv('OPENAI_MODEL', 'gpt-3.5-turbo')
        self.temperature = float(os.getenv('OPENAI_TEMPERATURE', '0.3'))
        self.max_tokens = int(os.getenv('OPENAI_MAX_TOKENS', '500'))
        
        # Jetson优化设置
        self.jetson_optimization = os.getenv('JETSON_OPTIMIZATION', 'false').lower() == 'true'
        self.max_concurrent_requests = int(os.getenv('MAX_CONCURRENT_REQUESTS', '2'))
        self.memory_limit_mb = int(os.getenv('MEMORY_LIMIT_MB', '4096'))
        
        self.logger = logging.getLogger(__name__)
        
        # 初始化客户端
        self._init_clients()
        
        print(f"🤖 LLM推理器初始化:")
        print(f"   提供商: {self.llm_provider}")
        print(f"   模型: {self.ollama_model if self.llm_provider == 'ollama' else self.openai_model}")
        print(f"   Jetson优化: {'启用' if self.jetson_optimization else '禁用'}")
    
    def _init_clients(self):
        """初始化各种LLM客户端"""
        self.openai_client = None
        self.ollama_available = False
        
        # 初始化OpenAI客户端
        if self.openai_api_key and self.llm_provider == 'openai':
            try:
                import openai
                self.openai_client = openai.OpenAI(api_key=self.openai_api_key)
                print("✅ OpenAI客户端初始化成功")
            except ImportError:
                print("⚠️  OpenAI库未安装")
            except Exception as e:
                print(f"❌ OpenAI客户端初始化失败: {e}")
        
        # 检查Ollama可用性
        if self.llm_provider == 'ollama':
            try:
                import requests
                response = requests.get(f"{self.ollama_base_url}/api/tags", timeout=5)
                if response.status_code == 200:
                    self.ollama_available = True
                    models = response.json().get('models', [])
                    model_names = [m['name'] for m in models]
                    print(f"✅ Ollama服务可用，检测到模型: {model_names}")
                    
                    # 检查目标模型是否存在
                    if not any(self.ollama_model in name for name in model_names):
                        print(f"⚠️  指定模型 {self.ollama_model} 未找到，将使用第一个可用模型")
                        if model_names:
                            self.ollama_model = model_names[0]
                            print(f"   切换到模型: {self.ollama_model}")
                else:
                    print(f"❌ Ollama服务不可用 (状态码: {response.status_code})")
            except Exception as e:
                print(f"❌ Ollama连接失败: {e}")
    
    async def _call_ollama(self, prompt: str, system_prompt: str = "") -> str:
        """调用Ollama本地推理"""
        if not self.ollama_available:
            return "Ollama服务不可用，使用模拟响应。"
        
        try:
            payload = {
                "model": self.ollama_model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "stream": False,
                "options": {
                    "temperature": self.temperature,
                    "num_predict": self.max_tokens
                }
            }
            
            # Jetson优化：减少并发和内存使用
            if self.jetson_optimization:
                payload["options"]["num_ctx"] = 2048  # 减少上下文长度
                payload["options"]["num_batch"] = 128  # 减少批处理大小
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.ollama_base_url}/api/chat",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=60)
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        return result.get('message', {}).get('content', '推理失败')
                    else:
                        error_text = await response.text()
                        self.logger.error(f"Ollama API错误: {response.status} - {error_text}")
                        return f"Ollama API调用失败: {response.status}"
        
        except asyncio.TimeoutError:
            return "Ollama推理超时，请检查模型大小和系统性能。"
        except Exception as e:
            self.logger.error(f"Ollama调用异常: {e}")
            return f"Ollama调用异常: {str(e)}"
    
    async def _call_openai(self, prompt: str, system_prompt: str = "") -> str:
        """调用OpenAI API"""
        if not self.openai_client:
            return "OpenAI客户端不可用，使用模拟响应。"
        
        try:
            response = await asyncio.to_thread(
                self.openai_client.chat.completions.create,
                model=self.openai_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            return response.choices[0].message.content
        
        except Exception as e:
            self.logger.error(f"OpenAI API调用失败: {e}")
            return f"OpenAI API调用失败: {str(e)}"
    
    def _generate_mock_response(self, scenario_type: str, analysis_type: str) -> str:
        """生成模拟响应"""
        mock_responses = {
            'scenario_analysis': {
                'highway': "这是一个高速公路场景。车辆以较高速度行驶，需要注意跟车距离和变道安全。当前交通密度适中，建议保持安全跟车距离。",
                'intersection': "这是一个交叉口场景。需要特别注意来自各个方向的交通流，信号灯状态，以及行人和自行车的动向。建议降低车速，提高警觉。",
                'roundabout': "这是一个环岛场景。需要注意环岛内的车辆优先权，正确的进入和驶出时机，以及其他车辆的意图判断。"
            },
            'risk_assessment': "基于传统风险模型的分析，当前场景存在中等风险。主要风险因素包括：车辆间距较近、相对速度较高。建议采取预防性驾驶策略。",
            'decision_making': "建议采取以下驾驶行为：1) 保持当前车道 2) 适当减速以增加安全距离 3) 提高对周围环境的监控 4) 准备应急制动。置信度：0.85"
        }
        
        base_response = mock_responses.get(analysis_type, {})
        if isinstance(base_response, dict):
            return base_response.get(scenario_type, "模拟LLM响应：场景分析完成。")
        return base_response
    
    async def analyze_scenario(self, scenario_data: Dict[str, Any]) -> Dict[str, Any]:
        """场景分析"""
        scenario_type = scenario_data.get('scenario_type', 'highway')
        
        # 构建分析提示
        system_prompt = """你是一个专业的自动驾驶场景分析专家。请根据提供的场景数据进行深入分析，
        包括场景理解、潜在风险识别、交通参与者行为预测等。回答要专业、简洁、有针对性。"""
        
        prompt = f"""
        请分析以下驾驶场景：
        
        场景类型：{scenario_type}
        自车信息：{scenario_data.get('ego_vehicle', {})}
        环境信息：{scenario_data.get('environment', {})}
        运动特征：{scenario_data.get('motion_features', {})}
        
        请提供：
        1. 场景理解和描述
        2. 主要交通参与者分析
        3. 潜在风险识别
        4. 建议关注点
        """
        
        # 根据配置选择推理后端
        if self.llm_provider == 'ollama':
            analysis_result = await self._call_ollama(prompt, system_prompt)
        elif self.llm_provider == 'openai':
            analysis_result = await self._call_openai(prompt, system_prompt)
        else:
            analysis_result = self._generate_mock_response(scenario_type, 'scenario_analysis')
        
        return {
            'scenario_understanding': analysis_result,
            'analysis_provider': self.llm_provider,
            'model_used': self.ollama_model if self.llm_provider == 'ollama' else self.openai_model,
            'timestamp': str(asyncio.get_event_loop().time())
        }
    
    async def assess_risk_with_llm(self, scenario_data: Dict[str, Any], traditional_risk: Dict[str, Any]) -> Dict[str, Any]:
        """LLM增强的风险评估"""
        
        system_prompt = """你是一个自动驾驶安全专家。请结合传统风险模型的结果和场景信息，
        进行综合风险评估。评估应该考虑多种因素，并给出明确的风险等级和解释。"""
        
        prompt = f"""
        请进行综合风险评估：
        
        传统风险评估结果：{traditional_risk.get('overall_risk', 0):.3f}
        场景数据：{scenario_data}
        
        请评估：
        1. 综合风险等级（低/中/高）
        2. 主要风险因素
        3. 风险评估依据
        4. 与传统模型结果的对比分析
        """
        
        if self.llm_provider == 'ollama':
            llm_analysis = await self._call_ollama(prompt, system_prompt)
        elif self.llm_provider == 'openai':
            llm_analysis = await self._call_openai(prompt, system_prompt)
        else:
            llm_analysis = self._generate_mock_response('', 'risk_assessment')
        
        # 解析LLM结果并融合风险评估
        traditional_risk_value = traditional_risk.get('overall_risk', 0)
        
        # 简单的风险融合逻辑
        if '高风险' in llm_analysis or '危险' in llm_analysis:
            llm_risk_factor = 1.2
        elif '低风险' in llm_analysis or '安全' in llm_analysis:
            llm_risk_factor = 0.8
        else:
            llm_risk_factor = 1.0
        
        fused_risk = min(traditional_risk_value * llm_risk_factor, 1.0)
        
        if fused_risk < 0.3:
            risk_level = 'low'
        elif fused_risk < 0.7:
            risk_level = 'medium'
        else:
            risk_level = 'high'
        
        return {
            'level': risk_level,
            'fused_risk_score': fused_risk,
            'traditional_risk': traditional_risk_value,
            'llm_risk_factor': llm_risk_factor,
            'explanation': llm_analysis,
            'provider': self.llm_provider
        }
    
    async def make_decision(self, scenario_data: Dict[str, Any], risk_assessment: Dict[str, Any]) -> Dict[str, Any]:
        """生成驾驶决策"""
        
        system_prompt = """你是一个自动驾驶决策专家。基于场景分析和风险评估，
        请给出具体的驾驶决策建议。决策应该安全、合理、可执行。"""
        
        prompt = f"""
        请基于以下信息做出驾驶决策：
        
        场景信息：{scenario_data}
        风险评估：{risk_assessment}
        
        请提供：
        1. 推荐的驾驶动作
        2. 决策置信度（0-1）
        3. 决策理由
        4. 备选方案
        """
        
        if self.llm_provider == 'ollama':
            decision_analysis = await self._call_ollama(prompt, system_prompt)
        elif self.llm_provider == 'openai':
            decision_analysis = await self._call_openai(prompt, system_prompt)
        else:
            decision_analysis = self._generate_mock_response('', 'decision_making')
        
        # 解析决策结果
        confidence = 0.85  # 默认置信度
        if '置信度' in decision_analysis:
            try:
                import re
                conf_match = re.search(r'置信度[：:]\s*([0-9.]+)', decision_analysis)
                if conf_match:
                    confidence = float(conf_match.group(1))
                    if confidence > 1:
                        confidence /= 100  # 如果是百分比形式
            except:
                pass
        
        # 确定推荐动作
        if '减速' in decision_analysis or '制动' in decision_analysis:
            recommended_action = 'decelerate'
        elif '加速' in decision_analysis:
            recommended_action = 'accelerate'
        elif '变道' in decision_analysis:
            recommended_action = 'change_lane'
        elif '停车' in decision_analysis:
            recommended_action = 'stop'
        else:
            recommended_action = 'maintain'
        
        # 安全验证
        is_safe = self._verify_decision_safety(scenario_data, recommended_action, risk_assessment)
        
        return {
            'recommended_action': recommended_action,
            'confidence': confidence,
            'reasoning': decision_analysis,
            'is_safe': is_safe,
            'provider': self.llm_provider,
            'safety_verified': True
        }
    
    def _verify_decision_safety(self, scenario_data: Dict, action: str, risk_assessment: Dict) -> bool:
        """验证决策安全性"""
        risk_level = risk_assessment.get('level', 'medium')
        
        # 高风险场景的安全检查
        if risk_level == 'high':
            if action in ['accelerate', 'change_lane']:
                return False  # 高风险下不建议激进操作
        
        # 基本安全性检查
        ego_speed = scenario_data.get('ego_vehicle', {}).get('speed', 0)
        if ego_speed > 30 and action == 'accelerate':
            return False  # 高速下不建议继续加速
        
        return True

# 为了向后兼容，保留原始类名
class LLMReasoner(EnhancedLLMReasoner):
    """向后兼容的LLM推理器"""
    pass
