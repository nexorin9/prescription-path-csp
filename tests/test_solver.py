# -*- coding: utf-8 -*-
"""
CP-SAT 求解器测试
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from engine.solver import PrescriptionSolver, PrescriptionSolution
from engine.constraint_model import (
    ConstraintModel,
    InteractionType,
    create_model_from_patient
)


class TestPrescriptionSolution:
    """测试处方求解结果"""

    def test_create_solution(self):
        solution = PrescriptionSolution(
            drugs=["D001", "D002"],
            dosages={"D001": 500.0, "D002": 200.0},
            frequencies={"D001": 3, "D002": 2},
            durations={"D001": 7, "D002": 5},
            routes={"D001": "口服", "D002": "口服"}
        )
        assert len(solution.drugs) == 2
        assert solution.dosages["D001"] == 500.0

    def test_to_dict(self):
        solution = PrescriptionSolution(
            drugs=["D001"],
            dosages={"D001": 500.0},
            frequencies={"D001": 3},
            durations={"D001": 7},
            routes={"D001": "口服"}
        )
        d = solution.to_dict()
        assert d["drugs"] == ["D001"]
        assert d["dosages"]["D001"] == 500.0


class TestPrescriptionSolver:
    """测试处方路径求解器"""

    def test_create_solver(self):
        model = ConstraintModel()
        solver = PrescriptionSolver(constraint_model=model)
        assert solver.constraint_model is model
        assert solver.time_limit_ms == 5000
        assert solver.num_solutions == 100

    def test_build_model(self):
        model = ConstraintModel()
        model.set_candidate_drugs(["D001", "D002", "D003"])
        model.add_allergy_constraint(["D003"])
        model.add_interaction_constraint(
            drug_a="D001",
            drug_b="D002",
            interaction_type=InteractionType.CONTRAINDICATED
        )

        solver = PrescriptionSolver(constraint_model=model)
        cp_model = solver.build_model()

        assert solver.model is not None
        assert len(solver.drug_vars) == 3
        assert len(solver.dosage_vars) == 3
        assert len(solver.frequency_vars) == 3

    def test_solve(self):
        model = ConstraintModel()
        model.set_candidate_drugs(["D001", "D002", "D003"])
        model.set_current_patient_context(
            diagnoses=["J18.9"],
            current_medications=[],
            allergy_drugs=[]
        )
        model.add_interaction_constraint(
            drug_a="D001",
            drug_b="D002",
            interaction_type=InteractionType.CONTRAINDICATED
        )

        solver = PrescriptionSolver(constraint_model=model)
        solver.time_limit_ms = 1000

        # 构建并求解
        solver.build_model()
        solutions = solver.solve()

        # 检查解的有效性
        for solution in solutions:
            drug_set = set(solution.drugs)
            # D001 和 D002 不能同时存在
            if "D001" in drug_set:
                assert "D002" not in drug_set
            if "D002" in drug_set:
                assert "D001" not in drug_set

    def test_enumerate_safe_prescriptions(self):
        model = ConstraintModel()
        model.set_current_patient_context(
            diagnoses=["J18.9"],
            current_medications=["D002"],
            allergy_drugs=["D005"]
        )
        model.add_interaction_constraint(
            drug_a="D001",
            drug_b="D002",
            interaction_type=InteractionType.CONTRAINDICATED
        )
        model.add_interaction_constraint(
            drug_a="D003",
            drug_b="D002",
            interaction_type=InteractionType.WARNING
        )

        solver = PrescriptionSolver(constraint_model=model)
        candidate_drugs = ["D001", "D002", "D003", "D004", "D005"]

        result = solver.enumerate_safe_prescriptions(candidate_drugs, max_count=10)

        # D002 在当前用药中
        assert not any(p["drug_code"] == "D002" and p["status"] == "safe" for p in result)
        # D001 与 D002 禁忌
        assert any(p["drug_code"] == "D001" and p["status"] == "contraindicated" for p in result)
        # D003 有警告
        assert any(p["drug_code"] == "D003" and p["status"] == "warning" for p in result)
        # D004 应该安全
        assert any(p["drug_code"] == "D004" and p["status"] == "safe" for p in result)
        # D005 过敏
        assert any(p["drug_code"] == "D005" and p["status"] == "contraindicated" for p in result)

    def test_get_safe_prescription_intervals(self):
        model = ConstraintModel()
        model.set_current_patient_context(
            diagnoses=["J18.9"],
            current_medications=[],
            allergy_drugs=[]
        )

        solver = PrescriptionSolver(constraint_model=model)
        candidate_drugs = ["D001", "D002", "D003"]

        result = solver.get_safe_prescription_intervals(candidate_drugs)

        assert "summary" in result
        assert "safe_prescriptions" in result
        assert "warning_prescriptions" in result
        assert "contraindicated_prescriptions" in result
        assert result["summary"]["total_candidates"] == 3

    def test_filter_drugs_already_in_model(self):
        """测试过滤已在模型中的药品"""
        model = ConstraintModel()
        model.set_candidate_drugs(["D001", "D002"])
        model.set_current_patient_context(
            diagnoses=[],
            current_medications=["D001"],
            allergy_drugs=[]
        )

        solver = PrescriptionSolver(constraint_model=model)
        result = solver.enumerate_safe_prescriptions(["D001", "D002"])

        # D001 不应该在安全列表中（已在当前用药）
        safe_codes = [p["drug_code"] for p in result if p["status"] == "safe"]
        assert "D001" not in safe_codes


class TestSolvePrescription:
    """测试便捷求解函数"""

    def test_solve_prescription_function_structure(self):
        """测试 solve_prescription 函数结构"""
        from engine.solver import solve_prescription
        import inspect

        sig = inspect.signature(solve_prescription)
        params = list(sig.parameters.keys())

        assert "patient" in params
        assert "candidate_drugs" in params
        assert "drug_dict_loader" in params
        assert "rule_engine" in params
        assert "interactions_data" in params


if __name__ == "__main__":
    pytest.main([__file__, "-v"])