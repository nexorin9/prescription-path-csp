# -*- coding: utf-8 -*-
"""
集成测试套件
测试数据加载 → 约束建模 → 求解 → 输出的完整流程
"""

import pytest
import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from engine.solver import PrescriptionSolver, solve_prescription
from engine.constraint_model import (
    ConstraintModel,
    InteractionType,
    create_model_from_patient
)
from data.patient import PatientProfileLoader


class TestFullFlowBasic:
    """基本完整流程测试"""

    def test_full_flow_simple_prescription(self, solver_with_data, sample_drug_codes):
        """
        测试简单处方场景的完整流程
        场景：普通患者，无过敏，无当前用药，选择退烧药
        """
        solver = solver_with_data(
            diagnoses=["J06.9"],
            current_medications=[],
            allergies=[],
            candidate_drugs=sample_drug_codes
        )

        # 执行求解
        result = solver.get_safe_prescription_intervals(sample_drug_codes)

        # 验证结果结构
        assert "summary" in result
        assert "safe_prescriptions" in result
        assert "warning_prescriptions" in result
        assert "contraindicated_prescriptions" in result

        # 验证汇总数据一致性
        total = (
            len(result["safe_prescriptions"]) +
            len(result["warning_prescriptions"]) +
            len(result["contraindicated_prescriptions"])
        )
        assert result["summary"]["total_candidates"] == len(sample_drug_codes)
        assert result["summary"]["total_candidates"] >= total

    def test_full_flow_with_allergy(self, solver_with_data, sample_drug_codes):
        """
        测试有过敏史的完整流程
        场景：患者对 D003 过敏
        """
        solver = solver_with_data(
            diagnoses=["J06.9"],
            current_medications=[],
            allergies=["D003"],
            candidate_drugs=sample_drug_codes
        )

        result = solver.get_safe_prescription_intervals(sample_drug_codes)

        # 验证过敏药品被正确标记为禁忌
        contra_codes = [
            p["drug_code"] for p in result["contraindicated_prescriptions"]
        ]
        assert "D003" in contra_codes

    def test_full_flow_with_current_medications(self, solver_with_data, sample_drug_codes):
        """
        测试有当前用药的完整流程
        场景：患者正在服用 D007（降压药）
        """
        solver = solver_with_data(
            diagnoses=["J06.9"],
            current_medications=["D007"],
            allergies=[],
            candidate_drugs=sample_drug_codes
        )

        result = solver.get_safe_prescription_intervals(sample_drug_codes)

        # D007 不应该在可选药品的结果中（已在当前用药）
        all_result_codes = (
            [p["drug_code"] for p in result["safe_prescriptions"]] +
            [p["drug_code"] for p in result["warning_prescriptions"]] +
            [p["drug_code"] for p in result["contraindicated_prescriptions"]]
        )
        assert "D007" not in all_result_codes

    def test_full_flow_enumerate_safe_prescriptions(
        self, solver_with_data, sample_drug_codes
    ):
        """
        测试安全处方枚举功能
        """
        solver = solver_with_data(
            diagnoses=["J18.9"],
            current_medications=["D002"],
            allergies=["D005"],
            candidate_drugs=sample_drug_codes
        )

        prescriptions = solver.enumerate_safe_prescriptions(
            sample_drug_codes, max_count=20
        )

        # 验证返回的是列表
        assert isinstance(prescriptions, list)
        assert len(prescriptions) <= 20

        # 验证每个处方的结构
        for p in prescriptions:
            assert "drug_code" in p
            assert "status" in p
            assert p["status"] in ["safe", "warning", "contraindicated"]


class TestFullFlowComplex:
    """复杂场景完整流程测试"""

    def test_full_flow_hypertension_patient(
        self, solver_with_data, hypertension_patient_context, drug_dict_loader
    ):
        """
        测试高血压患者的完整流程
        包含：高血压诊断、当前降压药、过敏史
        """
        context = hypertension_patient_context
        solver = solver_with_data(
            diagnoses=context["diagnoses"],
            current_medications=context["current_medications"],
            allergies=context["allergies"],
            candidate_drugs=["D001", "D002", "D003", "D004", "D005"]
        )

        result = solver.get_safe_prescription_intervals(
            ["D001", "D002", "D003", "D004", "D005"]
        )

        # 验证结果完整性
        assert result["summary"]["total_candidates"] == 5

        # 过敏药 D003 应该在禁忌列表
        contra_codes = [
            p["drug_code"] for p in result["contraindicated_prescriptions"]
        ]
        assert "D003" in contra_codes

        # 当前用药 D007 不应该在结果中
        all_codes = (
            [p["drug_code"] for p in result["safe_prescriptions"]] +
            [p["drug_code"] for p in result["warning_prescriptions"]] +
            [p["drug_code"] for p in result["contraindicated_prescriptions"]]
        )
        assert "D007" not in all_codes

    def test_full_flow_diabetes_patient(
        self, solver_with_data, diabetes_patient_context
    ):
        """
        测试糖尿病合并高血压患者的完整流程
        包含：多种诊断、多种当前用药、过敏史
        """
        context = diabetes_patient_context
        solver = solver_with_data(
            diagnoses=context["diagnoses"],
            current_medications=context["current_medications"],
            allergies=context["allergies"],
            candidate_drugs=["D001", "D002", "D003", "D004", "D005"]
        )

        result = solver.get_safe_prescription_intervals(
            ["D001", "D002", "D003", "D004", "D005"]
        )

        # 验证结果结构
        assert "summary" in result
        assert result["summary"]["total_candidates"] == 5

        # 过敏药 D002 应该在禁忌列表
        contra_codes = [
            p["drug_code"] for p in result["contraindicated_prescriptions"]
        ]
        assert "D002" in contra_codes

        # 当前用药不应该重复出现
        all_codes = (
            [p["drug_code"] for p in result["safe_prescriptions"]] +
            [p["drug_code"] for p in result["warning_prescriptions"]] +
            [p["drug_code"] for p in result["contraindicated_prescriptions"]]
        )
        for med in context["current_medications"]:
            assert med not in all_codes

    def test_full_flow_with_insurance_constraints(
        self, solver_with_data, interactions_data, rule_engine, drug_dict_loader
    ):
        """
        测试带医保规则约束的完整流程
        """
        # 使用有医保限制的药品
        candidate_drugs = ["D005", "D006", "D007"]

        solver = solver_with_data(
            diagnoses=["J18.9"],
            current_medications=[],
            allergies=[],
            candidate_drugs=candidate_drugs
        )

        result = solver.get_safe_prescription_intervals(candidate_drugs)

        # 验证结果存在
        assert result is not None
        assert "summary" in result

    def test_full_flow_multiple_interactions(
        self, solver_with_data, interactions_data
    ):
        """
        测试多重相互作用的完整流程
        场景：一个药品与多个药品有相互作用
        """
        # 创建有复杂相互作用关系的测试数据
        model = ConstraintModel()
        model.set_current_patient_context(
            diagnoses=["J18.9"],
            current_medications=["D002", "D003"],
            allergy_drugs=[]
        )

        # 添加多个相互作用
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
        model.add_interaction_constraint(
            drug_a="D004",
            drug_b="D002",
            interaction_type=InteractionType.CONTRAINDICATED
        )

        solver = PrescriptionSolver(constraint_model=model)
        candidate_drugs = ["D001", "D002", "D003", "D004", "D005"]

        result = solver.get_safe_prescription_intervals(candidate_drugs)

        # D001 与 D002 禁忌，应该在禁忌列表
        contra_codes = [
            p["drug_code"] for p in result["contraindicated_prescriptions"]
        ]
        assert "D001" in contra_codes

        # D004 与 D002 禁忌，应该在禁忌列表
        assert "D004" in contra_codes

    def test_full_flow_patient_profile_loading(
        self, patient_profiles, interactions_data, rule_engine, drug_dict_loader
    ):
        """
        测试从患者档案加载数据的完整流程
        """
        assert len(patient_profiles) > 0

        # 使用第一个患者档案
        patient = patient_profiles[0]

        # 提取患者信息
        diagnoses = [d.code for d in patient.diagnoses]
        allergies = patient.get_allergy_drug_codes()
        current_meds = patient.get_current_drug_codes()

        # 构建保险规则
        candidate_drugs = ["D001", "D002", "D003", "D004", "D005"]
        insurance_rules = {}
        for drug_code in candidate_drugs:
            restriction = rule_engine.get_restrictions_for_drug(drug_code)
            if restriction:
                insurance_rules[drug_code] = {
                    "max_dose_per_day": restriction.max_dose_per_day,
                    "max_duration_days": restriction.max_duration_days,
                    "requires_prior_auth": restriction.requires_prior_auth
                }

        # 创建模型
        model = create_model_from_patient(
            diagnoses=diagnoses,
            allergies=allergies,
            current_medications=current_meds,
            drug_interactions=interactions_data,
            insurance_rules=insurance_rules
        )
        model.set_candidate_drugs(candidate_drugs)

        # 创建求解器
        solver = PrescriptionSolver(
            constraint_model=model,
            drug_dict_loader=drug_dict_loader,
            rule_engine=rule_engine
        )

        # 执行求解
        result = solver.get_safe_prescription_intervals(candidate_drugs)

        # 验证结果
        assert result is not None
        assert "summary" in result


class TestBatchProcessing:
    """批量处理测试"""

    def test_batch_processing_multiple_patients(
        self, drug_dict_loader, interactions_data, rule_engine
    ):
        """
        测试批量处理多个患者
        """
        from cli import process_batch

        batch_input = [
            {
                'patient_id': 'BATCH001',
                'patient_name': '批量测试患者1',
                'diagnoses': [{'code': 'J06.9', 'name': '急性上呼吸道感染'}],
                'allergies': [],
                'current_medications': []
            },
            {
                'patient_id': 'BATCH002',
                'patient_name': '批量测试患者2',
                'diagnoses': [{'code': 'I10', 'name': '原发性高血压'}],
                'allergies': [{'drug_code': 'D003', 'reaction_type': '皮疹', 'severity': 3}],
                'current_medications': [{'drug_code': 'D007', 'dose': '5mg', 'frequency': 'QD', 'start_date': '2024-01-01'}]
            },
            {
                'patient_id': 'BATCH003',
                'patient_name': '批量测试患者3',
                'diagnoses': [{'code': 'E11', 'name': '2型糖尿病'}],
                'allergies': [{'drug_code': 'D002', 'reaction_type': '过敏性休克', 'severity': 9}],
                'current_medications': [{'drug_code': 'D011', 'dose': '500mg', 'frequency': 'TID', 'start_date': '2024-02-01'}]
            }
        ]

        results = process_batch(
            batch_input=batch_input,
            drug_dict_loader=drug_dict_loader,
            interactions_data=interactions_data,
            rule_engine=rule_engine,
            output_format='text'
        )

        # 验证结果数量
        assert len(results) == 3

        # 验证每个结果的结构
        for result in results:
            assert 'patient_id' in result
            assert 'patient_name' in result
            assert 'result' in result
            assert 'summary' in result['result']

        # 验证特定患者结果
        patient_ids = [r['patient_id'] for r in results]
        assert 'BATCH001' in patient_ids
        assert 'BATCH002' in patient_ids
        assert 'BATCH003' in patient_ids

    def test_batch_results_structure(
        self, drug_dict_loader, interactions_data, rule_engine
    ):
        """
        测试批量处理结果的结构完整性
        """
        from cli import process_batch

        batch_input = [
            {
                'patient_id': 'STRUCT001',
                'patient_name': '结构测试患者',
                'diagnoses': [{'code': 'J18.9', 'name': '肺炎'}],
                'allergies': [],
                'current_medications': []
            }
        ]

        results = process_batch(
            batch_input=batch_input,
            drug_dict_loader=drug_dict_loader,
            interactions_data=interactions_data,
            rule_engine=rule_engine,
            output_format='text'
        )

        assert len(results) == 1
        result = results[0]

        # 验证顶层结构
        assert result['patient_id'] == 'STRUCT001'
        assert result['patient_name'] == '结构测试患者'
        assert 'result' in result

        # 验证 result 结构
        r = result['result']
        assert 'summary' in r
        assert 'safe_prescriptions' in r
        assert 'warning_prescriptions' in r
        assert 'contraindicated_prescriptions' in r

        # 验证 summary 结构
        summary = r['summary']
        assert 'total_candidates' in summary
        assert 'safe_count' in summary
        assert 'warning_count' in summary
        assert 'contraindicated_count' in summary


class TestErrorHandling:
    """错误处理测试"""

    def test_empty_candidate_drugs(self, solver_with_data):
        """
        测试空候选药品列表
        """
        solver = solver_with_data(
            diagnoses=["J06.9"],
            current_medications=[],
            allergies=[],
            candidate_drugs=[]
        )

        result = solver.get_safe_prescription_intervals([])

        # 应该返回空结果
        assert result["summary"]["total_candidates"] == 0
        assert len(result["safe_prescriptions"]) == 0

    def test_empty_diagnoses(self, solver_with_data, sample_drug_codes):
        """
        测试空诊断列表
        """
        solver = solver_with_data(
            diagnoses=[],
            current_medications=[],
            allergies=[],
            candidate_drugs=sample_drug_codes
        )

        result = solver.get_safe_prescription_intervals(sample_drug_codes)

        # 应该正常返回结果
        assert result["summary"]["total_candidates"] == len(sample_drug_codes)

    def test_no_interactions_found(self, solver_with_data, interactions_data):
        """
        测试无相互作用数据时的处理
        """
        # 创建一个与所有药品都没有相互作用的候选列表
        model = ConstraintModel()
        model.set_current_patient_context(
            diagnoses=["J06.9"],
            current_medications=[],
            allergy_drugs=[]
        )
        # 不添加任何相互作用约束

        solver = PrescriptionSolver(constraint_model=model)
        candidate_drugs = ["D001", "D002", "D003"]

        result = solver.get_safe_prescription_intervals(candidate_drugs)

        # 所有药品应该在安全列表
        assert len(result["contraindicated_prescriptions"]) == 0

    def test_unknown_drug_codes(self, solver_with_data):
        """
        测试未知药品代码的处理
        """
        solver = solver_with_data(
            diagnoses=["J06.9"],
            current_medications=[],
            allergies=[],
            candidate_drugs=["UNKNOWN001", "UNKNOWN002", "D001"]
        )

        result = solver.get_safe_prescription_intervals(
            ["UNKNOWN001", "UNKNOWN002", "D001"]
        )

        # 系统应该能处理未知代码而不崩溃
        assert result is not None
        assert "summary" in result

    def test_model_without_candidates(self, solver_with_data):
        """
        测试未设置候选药品的模型
        """
        model = ConstraintModel()
        model.set_current_patient_context(
            diagnoses=["J06.9"],
            current_medications=[],
            allergy_drugs=[]
        )

        solver = PrescriptionSolver(constraint_model=model)

        # 不设置 candidate_drugs，直接调用
        result = solver.get_safe_prescription_intervals([])

        # 应该返回空结果而不是崩溃
        assert result["summary"]["total_candidates"] == 0

    def test_interaction_constraint_with_missing_drug(
        self, solver_with_data
    ):
        """
        测试相互作用约束中引用不存在的药品
        """
        model = ConstraintModel()
        model.set_candidate_drugs(["D001", "D002"])
        model.set_current_patient_context(
            diagnoses=["J06.9"],
            current_medications=["NONEXISTENT"],
            allergy_drugs=[]
        )

        # 添加约束时引用不存在的药品
        model.add_interaction_constraint(
            drug_a="D001",
            drug_b="NONEXISTENT",
            interaction_type=InteractionType.CONTRAINDICATED
        )

        solver = PrescriptionSolver(constraint_model=model)
        result = solver.get_safe_prescription_intervals(["D001", "D002"])

        # 应该正常处理而不崩溃
        assert result is not None


class TestSolvePrescriptionFunction:
    """便捷求解函数测试"""

    def test_solve_prescription_basic(
        self, patient_profiles, drug_dict_loader, interactions_data, rule_engine
    ):
        """
        测试 solve_prescription 便捷函数
        """
        if not patient_profiles:
            pytest.skip("需要患者档案数据")

        patient = patient_profiles[0]
        candidate_drugs = ["D001", "D002", "D003", "D004", "D005"]

        result = solve_prescription(
            patient=patient,
            candidate_drugs=candidate_drugs,
            drug_dict_loader=drug_dict_loader,
            rule_engine=rule_engine,
            interactions_data=interactions_data
        )

        # 验证结果结构
        assert "summary" in result
        assert "safe_prescriptions" in result
        assert "warning_prescriptions" in result
        assert "contraindicated_prescriptions" in result


class TestDataConsistency:
    """数据一致性测试"""

    def test_patient_profiles_load(self, patient_profiles):
        """
        测试患者档案加载
        """
        assert len(patient_profiles) > 0

        for patient in patient_profiles:
            # 验证基本字段
            assert patient.id is not None
            assert patient.name is not None

            # 验证诊断列表
            for diag in patient.diagnoses:
                assert diag.code is not None
                assert diag.name is not None

    def test_interactions_data_structure(self, interactions_data):
        """
        测试相互作用数据结构
        """
        assert isinstance(interactions_data, list)

        for interaction in interactions_data:
            assert "drug_a" in interaction
            assert "drug_b" in interaction
            assert "type" in interaction

    def test_solver_produces_valid_statuses(
        self, solver_with_data, sample_drug_codes
    ):
        """
        测试求解器产生的状态值都是有效的
        """
        solver = solver_with_data(
            diagnoses=["J06.9"],
            current_medications=["D002"],
            allergies=["D005"],
            candidate_drugs=sample_drug_codes
        )

        result = solver.get_safe_prescription_intervals(sample_drug_codes)

        valid_statuses = {"safe", "warning", "contraindicated"}

        for p in result["safe_prescriptions"]:
            assert p["status"] in valid_statuses

        for p in result["warning_prescriptions"]:
            assert p["status"] in valid_statuses

        for p in result["contraindicated_prescriptions"]:
            assert p["status"] in valid_statuses


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
