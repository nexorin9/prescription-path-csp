# -*- coding: utf-8 -*-
"""
处方路径推荐引擎测试
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from engine.recommendation_engine import (
    RecommendationEngine,
    SafePrescription
)


class TestSafePrescription:
    """测试安全处方数据结构"""

    def test_create_safe_prescription(self):
        prescription = SafePrescription(
            drug_code="D001",
            drug_name="阿莫西林",
            dosage="500mg",
            frequency="每日3次",
            route="口服",
            duration="7天",
            safety_level="safe",
            warnings=[],
            compliance_notes=["日剂量不超过2000mg"]
        )
        assert prescription.drug_code == "D001"
        assert prescription.safety_level == "safe"


class TestRecommendationEngine:
    """测试推荐引擎"""

    def test_create_engine(self):
        engine = RecommendationEngine()
        assert engine.drug_dict_loader is None

    def test_generate_safe_drug_list(self):
        engine = RecommendationEngine()
        safe_drugs = ["D001", "D002", "D003"]

        result = engine.generate_safe_drug_list(safe_drugs)

        assert len(result) == 3
        assert result[0]["drug_code"] == "D001"
        assert result[0]["safety_level"] == "safe"

    def test_generate_dosage_recommendation(self):
        engine = RecommendationEngine()

        result = engine.generate_dosage_recommendation(
            drug_code="D001",
            dosage_range={"min": 250, "max": 500},
            frequency=3,
            duration=7
        )

        assert result["drug_code"] == "D001"
        assert result["frequency"] == 3
        assert result["duration"] == 7

    def test_generate_compliance_notes(self):
        engine = RecommendationEngine()

        notes = engine.generate_compliance_notes("D001", {
            "D001": {
                "max_dose_per_day": 2000,
                "max_duration_days": 7,
                "requires_prior_auth": True
            }
        })

        assert len(notes) > 0
        assert any("2000" in note for note in notes)

    def test_generate_compliance_notes_no_rules(self):
        engine = RecommendationEngine()

        notes = engine.generate_compliance_notes("D001", None)

        assert len(notes) == 1
        assert "暂无特殊医保限制" in notes[0]

    def test_format_prescription_output(self):
        engine = RecommendationEngine()

        prescription = SafePrescription(
            drug_code="D001",
            drug_name="阿莫西林",
            dosage="500mg",
            frequency="每日3次",
            route="口服",
            duration="7天",
            safety_level="safe",
            warnings=[],
            compliance_notes=["日剂量不超过2000mg"]
        )

        output = engine.format_prescription_output(prescription)

        assert "D001" in output
        assert "阿莫西林" in output
        assert "safe" in output

    def test_prioritize_by_safety(self):
        engine = RecommendationEngine()

        prescriptions = [
            {"drug_code": "D001", "safety_level": "warning"},
            {"drug_code": "D002", "safety_level": "safe"},
            {"drug_code": "D003", "safety_level": "contraindicated"}
        ]

        result = engine.prioritize_by_safety(prescriptions)

        assert result[0]["drug_code"] == "D002"  # safe first
        assert result[1]["drug_code"] == "D001"  # warning second
        assert result[2]["drug_code"] == "D003"  # contraindicated last

    def test_generate_prescription_report(self):
        engine = RecommendationEngine()

        solver_result = {
            "summary": {
                "total_candidates": 5,
                "safe_count": 2,
                "warning_count": 1,
                "contraindicated_count": 2
            },
            "safe_prescriptions": [
                {"drug_code": "D001", "name": "阿莫西林", "form": "胶囊", "dose": "500mg"}
            ],
            "warning_prescriptions": [
                {"drug_code": "D002", "name": "布洛芬", "form": "片剂", "dose": "200mg", "interaction_warnings": ["D001"]}
            ],
            "contraindicated_prescriptions": [
                {"drug_code": "D003", "name": "华法林", "form": "片剂", "dose": "5mg", "contraindicated_drugs": ["D001", "D002"]}
            ]
        }

        report = engine.generate_prescription_report(solver_result)

        assert "summary" in report
        assert len(report["safe_drugs"]) == 1
        assert len(report["warning_drugs"]) == 1
        assert len(report["contraindicated_drugs"]) == 1
        assert report["safe_drugs"][0]["safety_level"] == "safe"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])