# -*- coding: utf-8 -*-
"""
CP-SAT 求解器
使用 Google OR-Tools CP-SAT 求解器实现处方路径求解
"""

import sys
import os
from typing import List, Dict, Optional, Any, Set

# 添加 src 路径以便导入
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

try:
    from ortools.sat.python import cp_model as ortools_cp
    CpModel = ortools_cp.CpModel
    IntVar = ortools_cp.IntVar
    CpSolver = ortools_cp.CpSolver
except ImportError:
    try:
        from ortools.sat import cp_model as ortools_cp
        CpModel = ortools_cp.CpModel
        IntVar = ortools_cp.IntVar
        CpSolver = ortools_cp.CpSolver
    except ImportError:
        ortools_cp = None
        CpModel = None
        IntVar = None
        CpSolver = None

from engine.constraint_model import (
    ConstraintModel,
    PrescriptionVariable,
    InteractionType,
    create_model_from_patient
)
from data.drug_dict import DrugDictLoader, Drug
from data.patient import PatientProfile
from data.insurance_rules import RuleEngine


class PrescriptionSolution:
    """处方求解结果"""

    def __init__(
        self,
        drugs: List[str],
        dosages: Dict[str, float],
        frequencies: Dict[str, int],
        durations: Dict[str, int],
        routes: Dict[str, str]
    ):
        self.drugs = drugs
        self.dosages = dosages
        self.frequencies = frequencies
        self.durations = durations
        self.routes = routes

    def to_dict(self) -> dict:
        return {
            "drugs": self.drugs,
            "dosages": self.dosages,
            "frequencies": self.frequencies,
            "durations": self.durations,
            "routes": self.routes
        }


class PrescriptionSolver:
    """
    处方路径 CP-SAT 求解器
    使用约束编程求解安全处方组合
    """

    def __init__(
        self,
        constraint_model: ConstraintModel,
        drug_dict_loader: Optional[DrugDictLoader] = None,
        rule_engine: Optional[RuleEngine] = None
    ):
        self.constraint_model = constraint_model
        self.drug_dict_loader = drug_dict_loader
        self.rule_engine = rule_engine
        self.model: Optional['CpModel'] = None
        self.solver: Optional['CpSolver'] = None

        # 求解器参数
        self.time_limit_ms = 5000  # 5秒超时
        self.num_solutions = 100  # 最多返回100个解

        # 中间变量（CP 模型变量）
        self.drug_vars: Dict[str, 'IntVar'] = {}
        self.dosage_vars: Dict[str, 'IntVar'] = {}
        self.frequency_vars: Dict[str, 'IntVar'] = {}
        self.duration_vars: Dict[str, 'IntVar'] = {}

    def _create_cp_model(self) -> 'CpModel':
        """创建 CP-SAT 模型"""
        if ortools_cp is None:
            raise ImportError("ortools 未安装，请运行: pip install ortools")
        return ortools_cp.CpModel()

    def _add_drug_selection_variables(self, model: 'CpModel') -> None:
        """添加药品选择变量（0/1 表示是否选择该药品）"""
        candidate_drugs = self.constraint_model.candidate_drugs

        for drug_code in candidate_drugs:
            # 主要选择变量：1 = 选择该药品，0 = 不选择
            self.drug_vars[drug_code] = model.NewBoolVar(f'select_{drug_code}')

            # 剂量变量（可选范围，单位：mg，乘以1000存储为整数）
            self.dosage_vars[drug_code] = model.NewIntVar(
                0, 10000, f'dose_{drug_code}'
            )

            # 频率变量（次/天）
            self.frequency_vars[drug_code] = model.NewIntVar(
                0, 6, f'freq_{drug_code}'
            )

            # 疗程变量（天）
            self.duration_vars[drug_code] = model.NewIntVar(
                0, 30, f'duration_{drug_code}'
            )

    def _add_allergy_constraints(self, model: 'CpModel') -> None:
        """添加过敏禁忌约束"""
        allergy_drugs = self.constraint_model.allergy_drugs
        current_meds = set(self.constraint_model.current_medications)

        for drug_code in self.drug_vars:
            if drug_code in allergy_drugs or drug_code in current_meds:
                # 如果是过敏药品或已在用药，则不能选择（设为0）
                model.Add(self.drug_vars[drug_code] == 0)

    def _add_interaction_constraints(self, model: 'CpModel') -> None:
        """添加药物相互作用约束"""
        for constraint in self.constraint_model.interaction_constraints:
            drug_a = constraint.drug_a
            drug_b = constraint.drug_b

            if drug_a not in self.drug_vars or drug_b not in self.drug_vars:
                continue

            var_a = self.drug_vars[drug_a]
            var_b = self.drug_vars[drug_b]

            if constraint.interaction_type == InteractionType.CONTRAINDICATED:
                # 绝对禁忌：两者不能同时选择
                model.Add(var_a + var_b <= 1)
            elif constraint.interaction_type == InteractionType.WARNING:
                # 警告：可以同时选择，但需要在输出中标记
                pass  # 警告在结果后处理中处理

    def _add_dosage_constraints(self, model: 'CpModel') -> None:
        """添加剂量约束"""
        for constraint in self.constraint_model.dosage_constraints:
            drug_code = constraint.drug_code
            if drug_code not in self.dosage_vars:
                continue

            dosage_var = self.dosage_vars[drug_code]

            if constraint.min_dose is not None:
                # 最小剂量约束：当药品被选中时，剂量必须 >= 最小值
                model.Add(dosage_var >= constraint.min_dose * 1000).OnlyEnforceIf(
                    self.drug_vars[drug_code]
                )

            if constraint.max_dose is not None:
                # 最大剂量约束：当药品被选中时，剂量必须 <= 最大值
                model.Add(dosage_var <= constraint.max_dose * 1000).OnlyEnforceIf(
                    self.drug_vars[drug_code]
                )

    def _add_insurance_constraints(self, model: 'CpModel') -> None:
        """添加医保规则约束"""
        for drug_code, rule in self.constraint_model.insurance_constraints.items():
            if drug_code not in self.drug_vars:
                continue

            if rule.get("max_dose_per_day"):
                max_dose = rule["max_dose_per_day"]
                if max_dose and max_dose > 0:
                    model.Add(
                        self.dosage_vars[drug_code] <= max_dose * 1000
                    ).OnlyEnforceIf(self.drug_vars[drug_code])

            if rule.get("max_duration_days"):
                max_days = rule["max_duration_days"]
                if max_days and max_days > 0:
                    model.Add(
                        self.duration_vars[drug_code] <= max_days
                    ).OnlyEnforceIf(self.drug_vars[drug_code])

    def build_model(self) -> 'CpModel':
        """从患者信息和约束构建 CP 模型"""
        model = self._create_cp_model()

        # 添加变量
        self._add_drug_selection_variables(model)

        # 添加约束
        self._add_allergy_constraints(model)
        self._add_interaction_constraints(model)
        self._add_dosage_constraints(model)
        self._add_insurance_constraints(model)

        # 最大化选择的药品数量（或其他目标函数）
        total_selected = sum(self.drug_vars.values())
        model.Maximize(total_selected)

        self.model = model
        return model

    def solve(self) -> List[PrescriptionSolution]:
        """执行求解，返回解决方案列表"""
        if self.model is None:
            self.build_model()

        solver = ortools_cp.CpSolver()
        solver.parameters.max_time_in_seconds = self.time_limit_ms / 1000.0
        solver.parameters.num_search_workers = 4

        solutions = []
        solution_count = 0

        # 收集所有药品代码
        all_drugs = list(self.drug_vars.keys())

        # 创建回调类，捕获所有必要变量
        class SolutionCallback(ortools_cp.CpSolverSolutionCallback):
            def __init__(self, drug_vars, dosage_vars, frequency_vars, duration_vars, solutions):
                super().__init__()
                self.drug_vars = drug_vars
                self.dosage_vars = dosage_vars
                self.frequency_vars = frequency_vars
                self.duration_vars = duration_vars
                self.solutions = solutions

            def OnSolutionCallback(self):
                nonlocal solution_count
                solution_count += 1

                drugs = []
                dosages = {}
                frequencies = {}
                durations = {}
                routes = {}

                for drug_code in all_drugs:
                    if self.Value(self.drug_vars[drug_code]) == 1:
                        drugs.append(drug_code)
                        dosages[drug_code] = self.Value(self.dosage_vars[drug_code]) / 1000.0
                        frequencies[drug_code] = self.Value(self.frequency_vars[drug_code])
                        durations[drug_code] = self.Value(self.duration_vars[drug_code])
                        routes[drug_code] = "口服"

                solution = PrescriptionSolution(
                    drugs=drugs,
                    dosages=dosages,
                    frequencies=frequencies,
                    durations=durations,
                    routes=routes
                )
                self.solutions.append(solution)

        callback = SolutionCallback(self.drug_vars, self.dosage_vars, self.frequency_vars, self.duration_vars, solutions)
        status = solver.Solve(self.model, callback)

        return solutions

    def enumerate_safe_prescriptions(
        self,
        candidate_drugs: List[str],
        max_count: int = 10
    ) -> List[Dict[str, Any]]:
        """
        枚举安全处方组合（不使用 CP-SAT，简化版）
        返回安全药品列表及其相关信息
        """
        self.constraint_model.set_candidate_drugs(candidate_drugs)

        current_meds = self.constraint_model.current_medications
        result = self.constraint_model.filter_safe_drugs(
            candidate_drugs=candidate_drugs,
            current_medications=current_meds
        )

        safe_drugs = result["safe"]
        warnings = result.get("warning", {})
        contraindications = result.get("contraindicated", {})

        # 构建输出
        prescriptions = []
        for drug_code in safe_drugs:
            drug_info = {}
            if self.drug_dict_loader:
                drug = self.drug_dict_loader.get_drug(drug_code)
                if drug:
                    drug_info = {
                        "code": drug.code,
                        "name": drug.name,
                        "form": drug.form,
                        "dose": drug.dose,
                        "manufacturer": drug.manufacturer
                    }

            prescriptions.append({
                "drug_code": drug_code,
                "status": "safe",
                "interaction_warnings": [],
                "contraindicated_drugs": [],
                **drug_info
            })

        # 添加警告药品
        for drug_code, warning_list in warnings.items():
            if drug_code in safe_drugs:  # 已经在安全列表中
                continue
            drug_info = {}
            if self.drug_dict_loader:
                drug = self.drug_dict_loader.get_drug(drug_code)
                if drug:
                    drug_info = {
                        "code": drug.code,
                        "name": drug.name,
                        "form": drug.form,
                        "dose": drug.dose
                    }

            prescriptions.append({
                "drug_code": drug_code,
                "status": "warning",
                "interaction_warnings": warning_list,
                "contraindicated_drugs": [],
                **drug_info
            })

        # 添加禁忌药品
        for drug_code, contra_list in contraindications.items():
            drug_info = {}
            if self.drug_dict_loader:
                drug = self.drug_dict_loader.get_drug(drug_code)
                if drug:
                    drug_info = {
                        "code": drug.code,
                        "name": drug.name,
                        "form": drug.form,
                        "dose": drug.dose
                    }

            prescriptions.append({
                "drug_code": drug_code,
                "status": "contraindicated",
                "interaction_warnings": [],
                "contraindicated_drugs": contra_list,
                **drug_info
            })

        return prescriptions[:max_count]

    def get_safe_prescription_intervals(
        self,
        candidate_drugs: List[str]
    ) -> Dict[str, Any]:
        """
        返回安全处方区间说明
        """
        prescriptions = self.enumerate_safe_prescriptions(candidate_drugs, max_count=50)

        safe = [p for p in prescriptions if p["status"] == "safe"]
        warning = [p for p in prescriptions if p["status"] == "warning"]
        contraindicated = [p for p in prescriptions if p["status"] == "contraindicated"]

        return {
            "summary": {
                "total_candidates": len(candidate_drugs),
                "safe_count": len(safe),
                "warning_count": len(warning),
                "contraindicated_count": len(contraindicated)
            },
            "safe_prescriptions": safe,
            "warning_prescriptions": warning,
            "contraindicated_prescriptions": contraindicated
        }


def solve_prescription(
    patient: PatientProfile,
    candidate_drugs: List[str],
    drug_dict_loader: DrugDictLoader,
    rule_engine: RuleEngine,
    interactions_data: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    便捷函数：求解安全处方

    Args:
        patient: 患者档案
        candidate_drugs: 可选药品代码列表
        drug_dict_loader: 药品字典加载器
        rule_engine: 医保规则引擎
        interactions_data: 相互作用数据

    Returns:
        安全处方区间说明
    """
    # 收集患者信息
    diagnoses = [d.code for d in patient.diagnoses]
    allergies = patient.get_allergy_drug_codes()
    current_meds = patient.get_current_drug_codes()

    # 构建约束模型
    insurance_rules = {}
    for drug_code in candidate_drugs:
        restriction = rule_engine.get_restrictions_for_drug(drug_code)
        if restriction:
            insurance_rules[drug_code] = {
                "max_dose_per_day": restriction.max_dose_per_day,
                "max_duration_days": restriction.max_duration_days,
                "requires_prior_auth": restriction.requires_prior_auth
            }

    model = create_model_from_patient(
        diagnoses=diagnoses,
        allergies=allergies,
        current_medications=current_meds,
        drug_interactions=interactions_data,
        insurance_rules=insurance_rules
    )

    # 创建求解器
    solver = PrescriptionSolver(
        constraint_model=model,
        drug_dict_loader=drug_dict_loader,
        rule_engine=rule_engine
    )

    # 获取安全处方区间
    return solver.get_safe_prescription_intervals(candidate_drugs)