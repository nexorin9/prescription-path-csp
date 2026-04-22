# -*- coding: utf-8 -*-
"""
约束建模引擎测试
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from engine.constraint_model import (
    ConstraintModel,
    PrescriptionVariable,
    DrugInteractionConstraint,
    InteractionType,
    PrescriptionRoute,
    create_model_from_patient
)


class TestPrescriptionVariable:
    """测试处方变量"""

    def test_create_variable(self):
        var = PrescriptionVariable(
            drug_code="D001",
            drug_name="阿莫西林",
            dose=500.0,
            dose_unit="mg",
            frequency=3,
            route="口服",
            duration=7
        )
        assert var.drug_code == "D001"
        assert var.dose == 500.0
        assert var.route == "口服"

    def test_to_dict(self):
        var = PrescriptionVariable(
            drug_code="D001",
            drug_name="阿莫西林",
            dose=500.0,
            frequency=3
        )
        d = var.to_dict()
        assert d["drug_code"] == "D001"
        assert d["dose"] == 500.0


class TestConstraintModel:
    """测试约束建模引擎"""

    def test_create_model(self):
        model = ConstraintModel()
        assert len(model.variables) == 0
        assert len(model.interaction_constraints) == 0

    def test_add_variable(self):
        model = ConstraintModel()
        var = PrescriptionVariable(drug_code="D001", drug_name="阿莫西林")
        model.add_variable(var)
        assert len(model.variables) == 1

    def test_add_interaction_constraint(self):
        model = ConstraintModel()
        model.add_interaction_constraint(
            drug_a="D001",
            drug_b="D002",
            interaction_type=InteractionType.CONTRAINDICATED,
            description="两药存在绝对禁忌",
            severity_score=9
        )
        assert len(model.interaction_constraints) == 1
        constraint = model.interaction_constraints[0]
        assert constraint.drug_a == "D001"
        assert constraint.drug_b == "D002"
        assert constraint.interaction_type == InteractionType.CONTRAINDICATED

    def test_add_dosage_constraint(self):
        model = ConstraintModel()
        model.add_dosage_constraint(
            drug_code="D001",
            min_dose=100.0,
            max_dose=1000.0,
            dose_unit="mg"
        )
        assert len(model.dosage_constraints) == 1

    def test_add_route_constraint(self):
        model = ConstraintModel()
        model.add_route_constraint("D001", ["口服", "注射"])
        assert "D001" in model.route_constraints
        assert "口服" in model.route_constraints["D001"]

    def test_add_time_window_constraint(self):
        model = ConstraintModel()
        model.add_time_window_constraint(
            drug_code="D001",
            min_interval_hours=6,
            max_interval_hours=24
        )
        assert len(model.time_window_constraints) == 1

    def test_add_allergy_constraint(self):
        model = ConstraintModel()
        model.add_allergy_constraint(["D001", "D002"])
        assert "D001" in model.allergy_constraints
        assert "D002" in model.allergy_constraints
        assert len(model.allergy_constraints) == 2

    def test_add_insurance_constraint(self):
        model = ConstraintModel()
        model.add_insurance_constraint(
            drug_code="D001",
            max_dose_per_day=2000.0,
            max_duration_days=7,
            requires_prior_auth=True
        )
        assert "D001" in model.insurance_constraints
        assert model.insurance_constraints["D001"]["max_dose_per_day"] == 2000.0

    def test_get_contraindicated_drugs(self):
        model = ConstraintModel()
        model.add_interaction_constraint(
            drug_a="D001",
            drug_b="D002",
            interaction_type=InteractionType.CONTRAINDICATED
        )
        model.add_interaction_constraint(
            drug_a="D001",
            drug_b="D003",
            interaction_type=InteractionType.CONTRAINDICATED
        )
        contraindicated = model.get_contraindicated_drugs("D001")
        assert "D002" in contraindicated
        assert "D003" in contraindicated

    def test_get_warning_drugs(self):
        model = ConstraintModel()
        model.add_interaction_constraint(
            drug_a="D001",
            drug_b="D004",
            interaction_type=InteractionType.WARNING
        )
        warnings = model.get_warning_drugs("D001")
        assert "D004" in warnings

    def test_filter_safe_drugs(self):
        model = ConstraintModel()
        # 使用 set_current_patient_context 设置过敏药品（这是 filter_safe_drugs 实际检查的属性）
        model.add_interaction_constraint(
            drug_a="D001",
            drug_b="D002",
            interaction_type=InteractionType.CONTRAINDICATED
        )
        model.add_interaction_constraint(
            drug_a="D001",
            drug_b="D003",
            interaction_type=InteractionType.WARNING
        )
        # 添加 D003 与 D002 之间的 WARNING（这样 D003 会触发警告）
        model.add_interaction_constraint(
            drug_a="D003",
            drug_b="D002",
            interaction_type=InteractionType.WARNING
        )

        candidates = ["D001", "D002", "D003", "D004", "D005"]
        current_meds = ["D002"]  # 已在用药
        # 通过 set_current_patient_context 设置过敏药品（这是 filter_safe_drugs 实际检查的）
        model.set_current_patient_context(
            diagnoses=[],
            current_medications=current_meds,
            allergy_drugs=["D005"]
        )

        result = model.filter_safe_drugs(candidates, current_meds)

        # D002 在当前用药中
        assert "D002" not in result["safe"]
        # D001 与 D002 禁忌
        assert "D001" in result["contraindicated"]
        # D003 与 D002 有警告
        assert "D003" in result["warning"]
        # D004 应该是安全的
        assert "D004" in result["safe"]
        # D005 过敏
        assert "D005" in result["contraindicated"]

    def test_set_candidate_drugs(self):
        model = ConstraintModel()
        model.set_candidate_drugs(["D001", "D002", "D003"])
        assert len(model.candidate_drugs) == 3

    def test_set_current_patient_context(self):
        model = ConstraintModel()
        model.set_current_patient_context(
            diagnoses=["J18.9", "I10"],
            current_medications=["D001"],
            allergy_drugs=["D005"]
        )
        assert "J18.9" in model.current_diagnoses
        assert "D001" in model.current_medications
        assert "D005" in model.allergy_drugs

    def test_to_dict(self):
        model = ConstraintModel()
        model.add_interaction_constraint(
            drug_a="D001",
            drug_b="D002",
            interaction_type=InteractionType.CONTRAINDICATED
        )
        d = model.to_dict()
        assert d["interaction_constraints_count"] == 1
        assert d["variables_count"] == 0


class TestCreateModelFromPatient:
    """测试从患者信息创建模型"""

    def test_create_model_from_patient(self):
        diagnoses = ["J18.9"]
        allergies = ["D005"]
        current_medications = ["D001"]
        drug_interactions = [
            {
                "drug_a": "D001",
                "drug_b": "D002",
                "type": "contraindicated",
                "description": "测试相互作用",
                "severity_score": 8
            }
        ]
        insurance_rules = {
            "D003": {
                "max_dose_per_day": 2000.0,
                "max_duration_days": 7
            }
        }

        model = create_model_from_patient(
            diagnoses, allergies, current_medications,
            drug_interactions, insurance_rules
        )

        assert "D005" in model.allergy_constraints
        assert "D001" in model.current_medications
        assert len(model.interaction_constraints) == 1
        assert "D003" in model.insurance_constraints


if __name__ == "__main__":
    pytest.main([__file__, "-v"])