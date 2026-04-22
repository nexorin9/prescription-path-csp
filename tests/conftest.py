# -*- coding: utf-8 -*-
"""
Pytest 配置和共享 fixtures
"""

import pytest
import sys
import os

# 添加 src 路径以便导入
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from data.drug_dict import DrugDictLoader
from data.patient import PatientProfileLoader
from data.insurance_rules import RuleEngine
from engine.solver import PrescriptionSolver
from engine.constraint_model import create_model_from_patient, InteractionType


@pytest.fixture(scope="session")
def project_root():
    """项目根目录"""
    return os.path.join(os.path.dirname(__file__), '..')


@pytest.fixture(scope="session")
def data_dir(project_root):
    """数据目录"""
    return os.path.join(project_root, 'data')


@pytest.fixture(scope="session")
def drug_dict_loader(data_dir):
    """药品字典加载器（会话级别缓存）"""
    loader = DrugDictLoader()
    loader.load_from_json(os.path.join(data_dir, 'drugs_sample.json'))
    return loader


@pytest.fixture(scope="session")
def interactions_data(data_dir):
    """药物相互作用数据"""
    import json
    with open(os.path.join(data_dir, 'interactions_sample.json'), 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data.get('interactions', [])


@pytest.fixture(scope="session")
def rule_engine(data_dir):
    """医保规则引擎（会话级别缓存）"""
    engine = RuleEngine()
    engine.load_from_yaml(os.path.join(data_dir, 'insurance_rules_sample.yaml'))
    return engine


@pytest.fixture(scope="session")
def patient_profiles(data_dir):
    """患者档案数据"""
    loader = PatientProfileLoader()
    loader.load_from_json(os.path.join(data_dir, 'patients_sample.json'))
    return loader.get_all_patients()


@pytest.fixture
def solver_with_data(drug_dict_loader, interactions_data, rule_engine):
    """创建带有数据的求解器实例"""
    def _create_solver(
        diagnoses=None,
        current_medications=None,
        allergies=None,
        candidate_drugs=None
    ):
        """工厂函数：创建配置好的求解器"""
        if diagnoses is None:
            diagnoses = []
        if current_medications is None:
            current_medications = []
        if allergies is None:
            allergies = []
        if candidate_drugs is None:
            candidate_drugs = []

        # 构建保险规则
        insurance_rules = {}
        for drug_code in candidate_drugs:
            restriction = rule_engine.get_restrictions_for_drug(drug_code)
            if restriction:
                insurance_rules[drug_code] = {
                    "max_dose_per_day": restriction.max_dose_per_day,
                    "max_duration_days": restriction.max_duration_days,
                    "requires_prior_auth": restriction.requires_prior_auth
                }

        # 创建约束模型
        model = create_model_from_patient(
            diagnoses=diagnoses,
            allergies=allergies,
            current_medications=current_medications,
            drug_interactions=interactions_data,
            insurance_rules=insurance_rules
        )

        if candidate_drugs:
            model.set_candidate_drugs(candidate_drugs)

        # 创建求解器
        solver = PrescriptionSolver(
            constraint_model=model,
            drug_dict_loader=drug_dict_loader,
            rule_engine=rule_engine
        )

        return solver

    return _create_solver


@pytest.fixture
def sample_drug_codes():
    """样本药品代码列表"""
    return [
        "D001", "D002", "D003", "D004", "D005",
        "D006", "D007", "D008", "D009", "D010"
    ]


@pytest.fixture
def hypertension_patient_context():
    """高血压患者上下文"""
    return {
        "diagnoses": ["I10"],
        "current_medications": ["D007"],
        "allergies": ["D003"]
    }


@pytest.fixture
def diabetes_patient_context():
    """糖尿病患者上下文"""
    return {
        "diagnoses": ["E11", "I10"],
        "current_medications": ["D011", "D007"],
        "allergies": ["D002"]
    }
