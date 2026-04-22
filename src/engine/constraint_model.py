# -*- coding: utf-8 -*-
"""
处方路径约束建模引擎 — 核心数据结构
将药品相互作用的领域知识转换为 CP-SAT 可处理的约束条件变量
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Any, Set


class InteractionType(Enum):
    """相互作用类型"""
    CONTRAINDICATED = "contraindicated"  # 绝对禁忌
    WARNING = "warning"                  # 警告
    CAUTION = "caution"                 # 慎用


class PrescriptionRoute(Enum):
    """给药途径"""
    ORAL = "口服"
    INJECTION = "注射"
    TOPICAL = "外用"
    INHALATION = "吸入"
    RECTAL = "直肠"


@dataclass
class PrescriptionVariable:
    """
    处方变量 — 代表一个可开立的药品处方
    CP-SAT 模型中的决策变量
    """
    drug_code: str                    # 药品代码
    drug_name: str = ""               # 药品名称
    dose: Optional[float] = None      # 剂量值（数值）
    dose_unit: str = "mg"            # 剂量单位
    frequency: Optional[int] = None  # 频率（次/天）
    route: str = "口服"              # 给药途径
    duration: Optional[int] = None    # 疗程（天）

    def to_dict(self) -> dict:
        return {
            "drug_code": self.drug_code,
            "drug_name": self.drug_name,
            "dose": self.dose,
            "dose_unit": self.dose_unit,
            "frequency": self.frequency,
            "route": self.route,
            "duration": self.duration
        }


@dataclass
class DrugInteractionConstraint:
    """药物相互作用约束"""
    drug_a: str           # 药品A代码
    drug_b: str           # 药品B代码
    interaction_type: InteractionType
    description: str = ""
    severity_score: int = 5  # 严重程度 1-10


@dataclass
class DosageConstraint:
    """剂量约束"""
    drug_code: str
    min_dose: Optional[float] = None
    max_dose: Optional[float] = None
    dose_unit: str = "mg"


@dataclass
class TimeWindowConstraint:
    """时间窗口约束（如用药间隔）"""
    drug_code: str
    min_interval_hours: int = 0
    max_interval_hours: Optional[int] = None


class ConstraintModel:
    """
    约束建模引擎核心
    构建 CP-SAT 模型的变量和约束
    """

    def __init__(self):
        # 变量集合
        self.variables: List[PrescriptionVariable] = []

        # 约束集合
        self.interaction_constraints: List[DrugInteractionConstraint] = []
        self.dosage_constraints: List[DosageConstraint] = []
        self.route_constraints: Dict[str, List[str]] = {}  # drug_code -> allowed_routes
        self.time_window_constraints: List[TimeWindowConstraint] = []
        self.allergy_constraints: Set[str] = set()  # 过敏药品代码集合
        self.insurance_constraints: Dict[str, Any] = {}  # 医保规则约束

        # 可选药品池（用于枚举安全处方）
        self.candidate_drugs: List[str] = []

        # 当前患者信息（用于约束生成）
        self.current_diagnoses: List[str] = []
        self.current_medications: List[str] = []
        self.allergy_drugs: Set[str] = set()

    def add_variable(self, variable: PrescriptionVariable) -> None:
        """添加处方变量"""
        self.variables.append(variable)

    def add_interaction_constraint(
        self, drug_a: str, drug_b: str,
        interaction_type: InteractionType,
        description: str = "",
        severity_score: int = 5
    ) -> None:
        """添加药物相互作用约束"""
        constraint = DrugInteractionConstraint(
            drug_a=drug_a,
            drug_b=drug_b,
            interaction_type=interaction_type,
            description=description,
            severity_score=severity_score
        )
        self.interaction_constraints.append(constraint)

    def add_dosage_constraint(
        self, drug_code: str,
        min_dose: Optional[float] = None,
        max_dose: Optional[float] = None,
        dose_unit: str = "mg"
    ) -> None:
        """添加剂量约束"""
        constraint = DosageConstraint(
            drug_code=drug_code,
            min_dose=min_dose,
            max_dose=max_dose,
            dose_unit=dose_unit
        )
        self.dosage_constraints.append(constraint)

    def add_route_constraint(self, drug_code: str, allowed_routes: List[str]) -> None:
        """添加给药途径约束"""
        self.route_constraints[drug_code] = allowed_routes

    def add_time_window_constraint(
        self, drug_code: str,
        min_interval_hours: int = 0,
        max_interval_hours: Optional[int] = None
    ) -> None:
        """添加时间窗口约束"""
        constraint = TimeWindowConstraint(
            drug_code=drug_code,
            min_interval_hours=min_interval_hours,
            max_interval_hours=max_interval_hours
        )
        self.time_window_constraints.append(constraint)

    def add_allergy_constraint(self, drug_codes: List[str]) -> None:
        """添加过敏禁忌约束"""
        for code in drug_codes:
            self.allergy_constraints.add(code)

    def add_insurance_constraint(
        self, drug_code: str,
        max_dose_per_day: Optional[float] = None,
        max_duration_days: Optional[int] = None,
        requires_prior_auth: bool = False
    ) -> None:
        """添加医保规则约束"""
        self.insurance_constraints[drug_code] = {
            "max_dose_per_day": max_dose_per_day,
            "max_duration_days": max_duration_days,
            "requires_prior_auth": requires_prior_auth
        }

    def set_candidate_drugs(self, drug_codes: List[str]) -> None:
        """设置可选药品池"""
        self.candidate_drugs = drug_codes

    def set_current_patient_context(
        self,
        diagnoses: List[str],
        current_medications: List[str],
        allergy_drugs: List[str]
    ) -> None:
        """设置当前患者上下文"""
        self.current_diagnoses = diagnoses
        self.current_medications = current_medications
        self.allergy_drugs = set(allergy_drugs)

    def get_interactions_for_drug(self, drug_code: str) -> List[DrugInteractionConstraint]:
        """获取与指定药品相关的所有相互作用约束"""
        result = []
        for constraint in self.interaction_constraints:
            if constraint.drug_a == drug_code or constraint.drug_b == drug_code:
                result.append(constraint)
        return result

    def get_contraindicated_drugs(self, drug_code: str) -> List[str]:
        """获取与指定药品绝对禁忌的所有药品代码"""
        result = []
        for constraint in self.interaction_constraints:
            if constraint.interaction_type == InteractionType.CONTRAINDICATED:
                if constraint.drug_a == drug_code:
                    result.append(constraint.drug_b)
                elif constraint.drug_b == drug_code:
                    result.append(constraint.drug_a)
        return result

    def get_warning_drugs(self, drug_code: str) -> List[str]:
        """获取与指定药品有警告的所有药品代码"""
        result = []
        for constraint in self.interaction_constraints:
            if constraint.interaction_type == InteractionType.WARNING:
                if constraint.drug_a == drug_code:
                    result.append(constraint.drug_b)
                elif constraint.drug_b == drug_code:
                    result.append(constraint.drug_a)
        return result

    def filter_safe_drugs(
        self,
        candidate_drugs: List[str],
        current_medications: List[str]
    ) -> Dict[str, List[str]]:
        """
        过滤安全药品
        返回: {
            'safe': [drug_codes],
            'contraindicated': {'drug_code': [conflict_codes]},
            'warning': {'drug_code': [conflict_codes]}
        }
        """
        safe = []
        contraindicated = {}
        warning = {}

        for drug in candidate_drugs:
            # 跳过过敏药品
            if drug in self.allergy_drugs:
                contraindicated[drug] = ["过敏"]
                continue

            # 跳过已在当前用药中的药品
            if drug in current_medications:
                continue

            # 检查相互作用
            has_contraindicated = False
            has_warning = False
            contraindicated_list = []
            warning_list = []

            for med in current_medications:
                for constraint in self.interaction_constraints:
                    if constraint.interaction_type == InteractionType.CONTRAINDICATED:
                        if (constraint.drug_a == drug and constraint.drug_b == med) or \
                           (constraint.drug_b == drug and constraint.drug_a == med):
                            has_contraindicated = True
                            contraindicated_list.append(med)
                    elif constraint.interaction_type == InteractionType.WARNING:
                        if (constraint.drug_a == drug and constraint.drug_b == med) or \
                           (constraint.drug_b == drug and constraint.drug_a == med):
                            has_warning = True
                            warning_list.append(med)

            if has_contraindicated:
                contraindicated[drug] = contraindicated_list
            elif has_warning:
                warning[drug] = warning_list
            else:
                safe.append(drug)

        return {
            "safe": safe,
            "contraindicated": contraindicated,
            "warning": warning
        }

    def to_dict(self) -> dict:
        """导出模型为字典"""
        return {
            "variables_count": len(self.variables),
            "interaction_constraints_count": len(self.interaction_constraints),
            "dosage_constraints_count": len(self.dosage_constraints),
            "route_constraints_count": len(self.route_constraints),
            "time_window_constraints_count": len(self.time_window_constraints),
            "allergy_constraints_count": len(self.allergy_constraints),
            "insurance_constraints_count": len(self.insurance_constraints),
            "candidate_drugs_count": len(self.candidate_drugs)
        }


def create_model_from_patient(
    diagnoses: List[str],
    allergies: List[str],
    current_medications: List[str],
    drug_interactions: List[Dict[str, Any]],
    insurance_rules: Dict[str, Any]
) -> ConstraintModel:
    """
    工厂函数：从患者信息创建约束模型
    """
    model = ConstraintModel()

    # 设置患者上下文
    model.set_current_patient_context(
        diagnoses=diagnoses,
        current_medications=current_medications,
        allergy_drugs=allergies
    )

    # 添加过敏约束
    model.add_allergy_constraint(allergies)

    # 添加药物相互作用约束
    for interaction in drug_interactions:
        model.add_interaction_constraint(
            drug_a=interaction.get("drug_a", ""),
            drug_b=interaction.get("drug_b", ""),
            interaction_type=InteractionType(interaction.get("type", "warning")),
            description=interaction.get("description", ""),
            severity_score=interaction.get("severity_score", 5)
        )

    # 添加医保规则约束
    for drug_code, rule in insurance_rules.items():
        model.add_insurance_constraint(
            drug_code=drug_code,
            max_dose_per_day=rule.get("max_dose_per_day"),
            max_duration_days=rule.get("max_duration_days"),
            requires_prior_auth=rule.get("requires_prior_auth", False)
        )

    return model