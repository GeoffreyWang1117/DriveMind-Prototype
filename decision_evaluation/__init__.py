"""
决策评估模块
Decision Evaluation Module

提供决策算法的基准实现和评估框架
"""

from .baseline_algorithms import (
    BaselineDecisionMaker,
    RuleBasedDecisionMaker,
    PIDControllerDecisionMaker,
    PotentialFieldDecisionMaker,
    IntelligentDriverModel,
    BaselineDecisionFactory,
    ControlCommand,
    DecisionAction
)

from .evaluation_engine import (
    DecisionEvaluator,
    EvaluationMetrics,
    ScenarioData
)

__all__ = [
    # 基准算法
    'BaselineDecisionMaker',
    'RuleBasedDecisionMaker',
    'PIDControllerDecisionMaker',
    'PotentialFieldDecisionMaker',
    'IntelligentDriverModel',
    'BaselineDecisionFactory',
    'ControlCommand',
    'DecisionAction',
    
    # 评估引擎
    'DecisionEvaluator',
    'EvaluationMetrics',
    'ScenarioData'
]

# 版本信息
__version__ = "1.0.0"
__author__ = "DriveMind Team"
__description__ = "自动驾驶决策算法基准测试与评估框架"
