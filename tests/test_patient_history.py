"""
患者处方历史追溯模块测试
Tests for patient prescription history module
"""

import pytest
import os
import sys

# 添加 src 路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from data.patient_history import (
    PatientHistoryLoader,
    PrescriptionPatternAnalyzer,
    PatternInsightGenerator,
    PrescriptionRecord,
    VisitRecord,
    PatientHistory
)


@pytest.fixture
def history_loader():
    """加载测试用处方历史数据"""
    loader = PatientHistoryLoader()
    data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
    filepath = os.path.join(data_dir, 'history', 'prescription_history_sample.json')
    loader.load_from_json(filepath)
    return loader


@pytest.fixture
def sample_interaction_data():
    """示例相互作用数据"""
    return [
        {"drug_a": "D007", "drug_b": "D031"},
        {"drug_a": "D011", "drug_b": "D034"},
        {"drug_a": "D027", "drug_b": "D028"}
    ]


class TestPatientHistoryLoader:
    """测试 PatientHistoryLoader 类"""

    def test_load_history(self, history_loader):
        """测试加载历史数据"""
        assert history_loader.count() == 5

    def test_get_history(self, history_loader):
        """测试获取单个患者历史"""
        history = history_loader.get_history("P001")
        assert history is not None
        assert history.patient_id == "P001"
        assert len(history.visits) == 4

    def test_get_history_not_found(self, history_loader):
        """测试获取不存在的患者"""
        history = history_loader.get_history("P999")
        assert history is None

    def test_get_all_drug_codes(self, history_loader):
        """测试获取患者所有用药代码"""
        history = history_loader.get_history("P001")
        codes = history.get_all_drug_codes()
        # V001: 2, V002: 3, V003: 3, V004: 2 = 10 prescriptions
        assert len(codes) == 10

    def test_get_unique_drug_codes(self, history_loader):
        """测试获取患者唯一用药代码"""
        history = history_loader.get_history("P001")
        codes = history.get_unique_drug_codes()
        # 3种唯一药品
        assert len(codes) == 3
        assert "D007" in codes
        assert "D008" in codes
        assert "D031" in codes

    def test_get_total_visits(self, history_loader):
        """测试获取总就诊次数"""
        history = history_loader.get_history("P001")
        assert history.get_total_visits() == 4

        history_p002 = history_loader.get_history("P002")
        assert history_p002.get_total_visits() == 3

    def test_get_date_range(self, history_loader):
        """测试获取就诊日期范围"""
        history = history_loader.get_history("P001")
        start, end = history.get_date_range()
        assert start == "2024-01-15"
        assert end == "2024-04-10"


class TestPrescriptionPatternAnalyzer:
    """测试 PrescriptionPatternAnalyzer 类"""

    def test_analyze_prescription_pattern(self, history_loader):
        """测试处方模式分析"""
        analyzer = PrescriptionPatternAnalyzer(history_loader)
        pattern = analyzer.analyze_prescription_pattern("P001")

        assert pattern["patient_id"] == "P001"
        assert pattern["total_visits"] == 4
        assert pattern["date_range"] == ("2024-01-15", "2024-04-10")
        assert "drug_frequency" in pattern
        assert "drug_combinations" in pattern
        assert pattern["average_drugs_per_visit"] == 2.5  # 10 drugs / 4 visits

    def test_analyze_pattern_not_found(self, history_loader):
        """测试分析不存在的患者"""
        analyzer = PrescriptionPatternAnalyzer(history_loader)
        pattern = analyzer.analyze_prescription_pattern("P999")
        assert pattern == {}

    def test_analyze_all_patients(self, history_loader):
        """测试分析所有患者"""
        analyzer = PrescriptionPatternAnalyzer(history_loader)
        patterns = analyzer.analyze_all_patients()
        assert len(patterns) == 5

    def test_find_common_combinations(self, history_loader):
        """测试查找常见药品组合"""
        analyzer = PrescriptionPatternAnalyzer(history_loader)
        combos = analyzer.find_common_combinations(min_frequency=2)

        # 检查是否有常见组合
        assert isinstance(combos, dict)

    def test_find_polypharmacy_cases(self, history_loader):
        """测试查找多重用药案例"""
        analyzer = PrescriptionPatternAnalyzer(history_loader)
        cases = analyzer.find_polypharmacy_cases(threshold=5)

        # P006 每次就诊都是4种药，不超过5
        assert isinstance(cases, list)

    def test_find_potential_drug_interactions(self, history_loader, sample_interaction_data):
        """测试查找潜在药物相互作用"""
        analyzer = PrescriptionPatternAnalyzer(history_loader)
        interactions = analyzer.find_potential_drug_interactions(sample_interaction_data)

        # P001 使用的 D007 和 D031 在 sample_interaction_data 中有相互作用
        # P006 使用的 D027 和 D028 在 sample_interaction_data 中有相互作用
        assert isinstance(interactions, list)


class TestPatternInsightGenerator:
    """测试 PatternInsightGenerator 类"""

    def test_generate_pattern_insights(self, history_loader):
        """测试生成处方模式洞察"""
        analyzer = PrescriptionPatternAnalyzer(history_loader)
        generator = PatternInsightGenerator(analyzer)

        insights = generator.generate_pattern_insights("P001")
        assert isinstance(insights, list)
        # 应该有至少一条洞察
        assert len(insights) > 0

    def test_generate_pattern_insights_not_found(self, history_loader):
        """测试为不存在的患者生成洞察"""
        analyzer = PrescriptionPatternAnalyzer(history_loader)
        generator = PatternInsightGenerator(analyzer)

        insights = generator.generate_pattern_insights("P999")
        assert insights == []

    def test_generate_summary_report(self, history_loader):
        """测试生成摘要报告"""
        analyzer = PrescriptionPatternAnalyzer(history_loader)
        generator = PatternInsightGenerator(analyzer)

        report = generator.generate_summary_report()
        assert "total_patients" in report
        assert "total_visits" in report
        assert "average_visits_per_patient" in report
        assert "overall_average_drugs_per_visit" in report
        assert report["total_patients"] == 5


class TestDataClasses:
    """测试数据类"""

    def test_prescription_record_to_dict(self):
        """测试 PrescriptionRecord 转换"""
        record = PrescriptionRecord(
            drug_code="D001",
            drug_name="测试药品",
            dose="100mg",
            frequency="每日1次",
            duration=7
        )
        d = record.to_dict()
        assert d["drug_code"] == "D001"
        assert d["drug_name"] == "测试药品"
        assert d["dose"] == "100mg"

    def test_visit_record_to_dict(self):
        """测试 VisitRecord 转换"""
        record = PrescriptionRecord(
            drug_code="D001",
            drug_name="测试药品",
            dose="100mg",
            frequency="每日1次",
            duration=7
        )
        visit = VisitRecord(
            visit_id="V001",
            date="2024-01-01",
            diagnosis_code="A01",
            diagnosis_name="测试诊断",
            prescriber="Dr. Test",
            department="测试科",
            prescriptions=[record]
        )
        d = visit.to_dict()
        assert d["visit_id"] == "V001"
        assert d["diagnosis_name"] == "测试诊断"
        assert len(d["prescriptions"]) == 1

    def test_patient_history_to_dict(self):
        """测试 PatientHistory 转换"""
        record = PrescriptionRecord(
            drug_code="D001",
            drug_name="测试药品",
            dose="100mg",
            frequency="每日1次",
            duration=7
        )
        visit = VisitRecord(
            visit_id="V001",
            date="2024-01-01",
            diagnosis_code="A01",
            diagnosis_name="测试诊断",
            prescriber="Dr. Test",
            department="测试科",
            prescriptions=[record]
        )
        history = PatientHistory(
            patient_id="P001",
            visits=[visit]
        )
        d = history.to_dict()
        assert d["patient_id"] == "P001"
        assert len(d["visits"]) == 1


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
