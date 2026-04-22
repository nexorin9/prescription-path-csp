# -*- coding: utf-8 -*-
"""
医保规则解析引擎测试
"""

import pytest
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src', 'data'))

from insurance_rules import RuleEngine, RuleType, DrugRestriction, DiagnosisRestriction


class TestRuleEngine:
    """测试医保规则解析引擎"""

    @pytest.fixture
    def rule_engine(self):
        """创建规则引擎实例"""
        engine = RuleEngine()
        yaml_path = os.path.join(
            os.path.dirname(__file__), '..', 'data', 'insurance_rules_sample.yaml'
        )
        engine.load_from_yaml(yaml_path)
        return engine

    def test_load_rules(self, rule_engine):
        """测试规则加载"""
        assert len(rule_engine.all_rules) > 0
        assert len(rule_engine.drug_restrictions) > 0
        assert len(rule_engine.diagnosis_restrictions) > 0

    def test_get_drug_restriction(self, rule_engine):
        """测试获取药品限制规则"""
        restriction = rule_engine.get_restrictions_for_drug("D003")
        assert restriction is not None
        assert restriction.drug_code == "D003"
        assert restriction.max_dose_per_day == 2000
        assert restriction.max_duration_days == 7

    def test_get_diagnosis_restriction(self, rule_engine):
        """测试获取诊断限制规则"""
        restriction = rule_engine.get_restrictions_for_diagnosis("J06.9")
        assert restriction is not None
        assert restriction.diagnosis_code == "J06.9"

    def test_check_drug_in_diagnosis_allowed(self, rule_engine):
        """测试药品在诊断下允许使用"""
        result = rule_engine.check_drug_in_diagnosis("J06.9", "D003")
        assert result['allowed'] == True

    def test_check_drug_in_diagnosis_restricted(self, rule_engine):
        """测试药品在诊断下受限"""
        result = rule_engine.check_drug_in_diagnosis("J06.9", "D005")
        assert result['allowed'] == False
        assert 'reason' in result

    def test_get_all_restricted_drugs(self, rule_engine):
        """测试获取诊断下所有受限药品"""
        restricted = rule_engine.get_all_restricted_drugs_for_diagnosis("J06.9")
        assert "D005" in restricted
        assert "D004" in restricted

    def test_incompatible_drugs(self, rule_engine):
        """测试获取不能联用的药品"""
        incompatible = rule_engine.get_incompatible_drugs("D008")
        assert "D024" in incompatible

    def test_validate_dosage_valid(self, rule_engine):
        """测试剂量验证 - 合规"""
        result = rule_engine.validate_dosage("D003", 1500)
        assert result['valid'] == True

    def test_validate_dosage_invalid(self, rule_engine):
        """测试剂量验证 - 超限"""
        result = rule_engine.validate_dosage("D003", 3000)
        assert result['valid'] == False
        assert result['max_allowed'] == 2000

    def test_requires_prior_auth(self, rule_engine):
        """测试是否需要事前审批"""
        restriction = rule_engine.get_restrictions_for_drug("D004")
        assert restriction.requires_prior_auth == True

        restriction = rule_engine.get_restrictions_for_drug("D003")
        assert restriction.requires_prior_auth == False

    def test_insurance_limit(self, rule_engine):
        """测试医保限价"""
        restriction = rule_engine.get_restrictions_for_drug("D005")
        assert restriction.insurance_limit == 25.00

    def test_rules_summary(self, rule_engine):
        """测试规则摘要"""
        summary = rule_engine.get_rules_summary()
        assert summary['total_rules'] == 10
        assert summary['drug_restrictions_count'] > 0
        assert summary['diagnosis_restrictions_count'] > 0

    def test_nonexistent_drug(self, rule_engine):
        """测试不存在的药品"""
        restriction = rule_engine.get_restrictions_for_drug("D999")
        assert restriction is None

    def test_nonexistent_diagnosis(self, rule_engine):
        """测试不存在的诊断"""
        restriction = rule_engine.get_restrictions_for_diagnosis("Z99.9")
        assert restriction is None


class TestRuleTypeEnum:
    """测试规则类型枚举"""

    def test_rule_type_values(self):
        """测试规则类型枚举值"""
        assert RuleType.HARD_CONSTRAINT.value == "hard_constraint"
        assert RuleType.SOFT_CONSTRAINT.value == "soft_constraint"
        assert RuleType.WARNING.value == "warning"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
