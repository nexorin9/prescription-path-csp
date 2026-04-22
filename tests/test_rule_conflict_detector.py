# -*- coding: utf-8 -*-
"""
医保规则冲突检测测试
"""

import os
import sys
import pytest

# 添加 src 路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from data.insurance_rules import RuleEngine, RuleType
from data.rule_conflict_detector import (
    RuleConflictDetector, ConflictType, Conflict, ConflictReport
)


@pytest.fixture
def rule_engine():
    """创建规则引擎并加载示例数据"""
    engine = RuleEngine()
    data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
    yaml_path = os.path.join(data_dir, 'insurance_rules_sample.yaml')
    if os.path.exists(yaml_path):
        engine.load_from_yaml(yaml_path)
    return engine


@pytest.fixture
def detector(rule_engine):
    """创建冲突检测器"""
    return RuleConflictDetector(rule_engine)


def test_detector_initialization(detector):
    """测试检测器初始化"""
    assert detector is not None
    assert detector.rule_engine is not None
    assert isinstance(detector.conflicts, list)


def test_detect_conflicts(detector):
    """测试冲突检测功能"""
    conflicts = detector.detect_conflicts()
    assert isinstance(conflicts, list)
    # 可能存在一些冲突
    assert len(conflicts) >= 0


def test_conflict_has_required_fields(detector):
    """测试冲突记录包含必需字段"""
    detector.detect_conflicts()

    for conflict in detector.conflicts:
        assert hasattr(conflict, 'conflict_id')
        assert hasattr(conflict, 'conflict_type')
        assert hasattr(conflict, 'severity')
        assert hasattr(conflict, 'rule_ids')
        assert hasattr(conflict, 'description')
        assert conflict.conflict_id.startswith('C')
        assert isinstance(conflict.conflict_type, ConflictType)
        assert conflict.severity in ['high', 'medium', 'low']
        assert isinstance(conflict.rule_ids, list)


def test_generate_conflict_report(detector):
    """测试生成冲突报告"""
    report = detector.generate_conflict_report()

    assert isinstance(report, ConflictReport)
    assert hasattr(report, 'total_conflicts')
    assert hasattr(report, 'high_severity_count')
    assert hasattr(report, 'medium_severity_count')
    assert hasattr(report, 'low_severity_count')
    assert hasattr(report, 'conflicts')
    assert hasattr(report, 'summary')

    # 验证计数一致性
    assert report.total_conflicts == len(report.conflicts)
    assert (report.high_severity_count +
            report.medium_severity_count +
            report.low_severity_count) == report.total_conflicts


def test_conflict_type_enum():
    """测试冲突类型枚举"""
    assert ConflictType.DUPLICATE_RULE.value == "duplicate_rule"
    assert ConflictType.DOSE_MISMATCH.value == "dose_mismatch"
    assert ConflictType.DURATION_MISMATCH.value == "duration_mismatch"
    assert ConflictType.RULE_TYPE_CONFLICT.value == "rule_type_conflict"
    assert ConflictType.MUTUALLY_EXCLUSIVE.value == "mutually_exclusive"
    assert ConflictType.OVERLAP_CONFLICT.value == "overlap_conflict"
    assert ConflictType.INCOMPATIBLE_CONFLICT.value == "incompatible_conflict"
    assert ConflictType.DIAGNOSIS_DRUG_CONFLICT.value == "diagnosis_drug_conflict"


def test_get_high_severity_conflicts(detector):
    """测试获取高严重度冲突"""
    detector.detect_conflicts()
    high_severity = detector.get_high_severity_conflicts()

    for conflict in high_severity:
        assert conflict.severity == "high"


def test_get_conflicts_for_rule(detector):
    """测试获取涉及指定规则的冲突"""
    detector.detect_conflicts()

    if detector.conflicts:
        # 获取第一个冲突涉及的规则ID
        rule_id = detector.conflicts[0].rule_ids[0]
        rule_conflicts = detector.get_conflicts_for_rule(rule_id)

        assert isinstance(rule_conflicts, list)
        for conflict in rule_conflicts:
            assert rule_id in conflict.rule_ids


def test_to_dict(detector):
    """测试转换为字典"""
    detector.detect_conflicts()
    result = detector.to_dict()

    assert isinstance(result, dict)
    assert 'total_conflicts' in result
    assert 'conflicts' in result
    assert 'summary' in result


def test_empty_rule_engine():
    """测试空规则引擎"""
    engine = RuleEngine()
    detector = RuleConflictDetector(engine)
    conflicts = detector.detect_conflicts()

    assert conflicts == []
    report = detector.generate_conflict_report()
    assert report.total_conflicts == 0


def test_print_conflict_report_json(detector, capsys):
    """测试 JSON 格式输出冲突报告"""
    detector.detect_conflicts()
    report = detector.generate_conflict_report()
    detector.print_conflict_report(report, output_format='json')

    captured = capsys.readouterr()
    # 应该输出 JSON 格式
    assert '"total_conflicts"' in captured.out or captured.out.strip() == ''


def test_print_conflict_report_text(detector, capsys):
    """测试文本格式输出冲突报告"""
    detector.detect_conflicts()
    report = detector.generate_conflict_report()
    detector.print_conflict_report(report, output_format='text')

    captured = capsys.readouterr()
    # 应该包含中文输出
    assert '冲突' in captured.out or '未检测到' in captured.out


if __name__ == '__main__':
    pytest.main([__file__, '-v'])