# -*- coding: utf-8 -*-
"""
处方路径推荐引擎
整合约束求解结果，生成用户友好的处方建议
"""

import sys
import os
from typing import List, Dict, Optional, Any
from dataclasses import dataclass

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from data.drug_dict import DrugDictLoader, Drug
from data.patient import PatientProfile
from engine.constraint_model import ConstraintModel, InteractionType
from engine.solver import PrescriptionSolver, PrescriptionSolution


@dataclass
class SafePrescription:
    """安全处方建议"""
    drug_code: str
    drug_name: str
    dosage: str
    frequency: str
    route: str
    duration: str
    safety_level: str  # safe, warning, contraindicated
    warnings: List[str]
    compliance_notes: List[str]


class RecommendationEngine:
    """
    处方路径推荐引擎
    整合约束求解结果，生成用户友好的处方建议
    """

    def __init__(
        self,
        drug_dict_loader: Optional[DrugDictLoader] = None
    ):
        self.drug_dict_loader = drug_dict_loader

    def generate_safe_drug_list(
        self,
        safe_drugs: List[str]
    ) -> List[Dict[str, Any]]:
        """
        生成安全药品列表

        Args:
            safe_drugs: 安全药品代码列表

        Returns:
            包含药品详情的列表
        """
        result = []
        for drug_code in safe_drugs:
            drug_info = {"drug_code": drug_code, "safety_level": "safe"}

            if self.drug_dict_loader:
                drug = self.drug_dict_loader.get_drug(drug_code)
                if drug:
                    drug_info = {
                        "drug_code": drug.code,
                        "drug_name": drug.name,
                        "form": drug.form,
                        "dose": drug.dose,
                        "manufacturer": drug.manufacturer,
                        "safety_level": "safe"
                    }

            result.append(drug_info)

        return result

    def generate_dosage_recommendation(
        self,
        drug_code: str,
        dosage_range: Optional[Dict[str, float]] = None,
        frequency: int = 3,
        duration: int = 7
    ) -> Dict[str, Any]:
        """
        生成剂量建议

        Args:
            drug_code: 药品代码
            dosage_range: 剂量范围 {"min": float, "max": float}
            frequency: 用药频率（次/天）
            duration: 疗程（天）

        Returns:
            剂量建议
        """
        recommendation = {
            "drug_code": drug_code,
            "suggested_dose": "",
            "frequency": frequency,
            "duration": duration,
            "unit": "mg"
        }

        if self.drug_dict_loader:
            drug = self.drug_dict_loader.get_drug(drug_code)
            if drug:
                recommendation["suggested_dose"] = drug.dose
                recommendation["form"] = drug.form

        if dosage_range:
            recommendation["min_dose"] = dosage_range.get("min", 0)
            recommendation["max_dose"] = dosage_range.get("max", 0)
            recommendation["suggested_dose"] = f"{dosage_range.get('min', 0)}-{dosage_range.get('max', 0)}mg"

        return recommendation

    def generate_compliance_notes(
        self,
        drug_code: str,
        insurance_rules: Optional[Dict[str, Any]] = None
    ) -> List[str]:
        """
        生成合规说明（规则判定，无 LLM）

        Args:
            drug_code: 药品代码
            insurance_rules: 医保规则

        Returns:
            合规说明列表
        """
        notes = []

        if not insurance_rules:
            notes.append("该药品暂无特殊医保限制")
            return notes

        rule = insurance_rules.get(drug_code)
        if not rule:
            notes.append("该药品暂无特殊医保限制")
            return notes

        if rule.get("max_dose_per_day"):
            notes.append(f"日剂量不超过 {rule['max_dose_per_day']}mg")

        if rule.get("max_duration_days"):
            notes.append(f"最大疗程 {rule['max_duration_days']} 天")

        if rule.get("requires_prior_auth"):
            notes.append("需要事前审批")

        return notes

    def format_prescription_output(
        self,
        prescription: SafePrescription
    ) -> str:
        """
        格式化输出处方

        Args:
            prescription: 安全处方

        Returns:
            格式化的处方文本
        """
        lines = [
            f"药品代码: {prescription.drug_code}",
            f"药品名称: {prescription.drug_name}",
            f"剂量: {prescription.dosage}",
            f"频率: {prescription.frequency}",
            f"途径: {prescription.route}",
            f"疗程: {prescription.duration}",
            f"安全等级: {prescription.safety_level}"
        ]

        if prescription.warnings:
            lines.append(f"警告: {', '.join(prescription.warnings)}")

        if prescription.compliance_notes:
            lines.append(f"合规说明: {', '.join(prescription.compliance_notes)}")

        return "\n".join(lines)

    def prioritize_by_safety(
        self,
        prescriptions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        按安全性优先级排序

        Args:
            prescriptions: 处方列表

        Returns:
            排序后的处方列表
        """
        def safety_priority(p: Dict[str, Any]) -> int:
            level = p.get("safety_level", "safe")
            if level == "safe":
                return 0
            elif level == "warning":
                return 1
            else:
                return 2

        return sorted(prescriptions, key=safety_priority)

    def generate_prescription_report(
        self,
        solver_result: Dict[str, Any],
        patient: Optional[PatientProfile] = None
    ) -> Dict[str, Any]:
        """
        生成完整的处方报告

        Args:
            solver_result: 求解器结果
            patient: 患者档案（可选）

        Returns:
            完整的处方报告
        """
        report = {
            "summary": solver_result.get("summary", {}),
            "safe_drugs": [],
            "warning_drugs": [],
            "contraindicated_drugs": []
        }

        # 处理安全药品
        for item in solver_result.get("safe_prescriptions", []):
            drug_code = item.get("drug_code", "")

            # 获取药品名称
            drug_name = item.get("name", drug_code)
            if self.drug_dict_loader:
                drug = self.drug_dict_loader.get_drug(drug_code)
                if drug:
                    drug_name = drug.name

            compliance_notes = self.generate_compliance_notes(
                drug_code,
                {}  # 可以传入医保规则
            )

            prescription = SafePrescription(
                drug_code=drug_code,
                drug_name=drug_name,
                dosage=item.get("dose", ""),
                frequency="每日3次",
                route="口服",
                duration="7天",
                safety_level="safe",
                warnings=[],
                compliance_notes=compliance_notes
            )

            report["safe_drugs"].append({
                "drug_code": drug_code,
                "drug_name": drug_name,
                "form": item.get("form", ""),
                "dose": item.get("dose", ""),
                "safety_level": "safe",
                "compliance_notes": compliance_notes
            })

        # 处理警告药品
        for item in solver_result.get("warning_prescriptions", []):
            drug_code = item.get("drug_code", "")

            drug_name = item.get("name", drug_code)
            if self.drug_dict_loader:
                drug = self.drug_dict_loader.get_drug(drug_code)
                if drug:
                    drug_name = drug.name

            report["warning_drugs"].append({
                "drug_code": drug_code,
                "drug_name": drug_name,
                "form": item.get("form", ""),
                "dose": item.get("dose", ""),
                "safety_level": "warning",
                "warnings": item.get("interaction_warnings", [])
            })

        # 处理禁忌药品
        for item in solver_result.get("contraindicated_prescriptions", []):
            drug_code = item.get("drug_code", "")

            drug_name = item.get("name", drug_code)
            if self.drug_dict_loader:
                drug = self.drug_dict_loader.get_drug(drug_code)
                if drug:
                    drug_name = drug.name

            report["contraindicated_drugs"].append({
                "drug_code": drug_code,
                "drug_name": drug_name,
                "form": item.get("form", ""),
                "dose": item.get("dose", ""),
                "safety_level": "contraindicated",
                "contraindicated_drugs": item.get("contraindicated_drugs", [])
            })

        # 添加患者信息（如果有）
        if patient:
            report["patient_info"] = {
                "id": patient.id,
                "name": patient.name,
                "diagnoses": [d.name for d in patient.diagnoses],
                "allergies": patient.get_allergy_drug_codes(),
                "current_medications": patient.get_current_drug_codes()
            }

        return report