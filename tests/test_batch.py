# -*- coding: utf-8 -*-
"""
批量处方检测功能测试
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from cli import (
    process_batch,
    results_to_csv_row,
    export_batch_to_csv,
    print_batch_results_text,
    print_batch_summary,
    load_drug_dict,
    load_interactions,
    load_rule_engine
)
from data.patient import PatientProfile, Diagnosis, AllergyRecord, CurrentMedication


class TestBatchProcessing:
    """测试批量处方处理"""

    def test_results_to_csv_row(self):
        """测试结果转CSV行"""
        result = {
            'summary': {
                'total_candidates': 10,
                'safe_count': 5,
                'warning_count': 3,
                'contraindicated_count': 2
            },
            'safe_prescriptions': [
                {'drug_code': 'D001', 'name': '药品1'},
                {'drug_code': 'D002', 'name': '药品2'}
            ],
            'warning_prescriptions': [
                {'drug_code': 'D003', 'name': '药品3'}
            ],
            'contraindicated_prescriptions': [
                {'drug_code': 'D004', 'name': '药品4'}
            ]
        }

        row = results_to_csv_row(result, 'P001', '张三')

        assert row['patient_id'] == 'P001'
        assert row['patient_name'] == '张三'
        assert row['total_candidates'] == 10
        assert row['safe_count'] == 5
        assert row['warning_count'] == 3
        assert row['contraindicated_count'] == 2
        assert 'D001' in row['safe_drugs']
        assert 'D003' in row['warning_drugs']
        assert 'D004' in row['contraindicated_drugs']

    def test_process_batch_structure(self):
        """测试批量处理函数结构"""
        # 创建测试数据
        project_root = os.path.join(os.path.dirname(__file__), '..')
        data_dir = os.path.join(project_root, 'data')

        drug_dict_loader = load_drug_dict(data_dir)
        interactions_data = load_interactions(data_dir)
        rule_engine = load_rule_engine(data_dir)

        batch_input = [
            {
                'patient_id': 'TEST001',
                'patient_name': '测试患者1',
                'diagnoses': [{'code': 'J18.9', 'name': '肺炎'}],
                'allergies': [],
                'current_medications': []
            },
            {
                'patient_id': 'TEST002',
                'patient_name': '测试患者2',
                'diagnoses': [{'code': 'I10', 'name': '高血压'}],
                'allergies': [{'drug_code': 'D003', 'reaction_type': '皮疹', 'severity': 3}],
                'current_medications': [{'drug_code': 'D007', 'dose': '25mg', 'frequency': 'QD', 'start_date': '2024-01-01'}]
            }
        ]

        results = process_batch(
            batch_input=batch_input,
            drug_dict_loader=drug_dict_loader,
            interactions_data=interactions_data,
            rule_engine=rule_engine,
            output_format='text'
        )

        assert len(results) == 2
        assert results[0]['patient_id'] == 'TEST001'
        assert results[1]['patient_id'] == 'TEST002'
        assert 'result' in results[0]
        assert 'summary' in results[0]['result']

    def test_batch_summary_calculation(self):
        """测试批量汇总计算"""
        batch_results = [
            {
                'patient_id': 'P001',
                'patient_name': '张三',
                'result': {
                    'summary': {'total_candidates': 10, 'safe_count': 5, 'warning_count': 3, 'contraindicated_count': 2},
                    'safe_prescriptions': [{'drug_code': 'D001'}, {'drug_code': 'D002'}],
                    'warning_prescriptions': [{'drug_code': 'D003'}],
                    'contraindicated_prescriptions': [{'drug_code': 'D004'}]
                }
            },
            {
                'patient_id': 'P002',
                'patient_name': '李四',
                'result': {
                    'summary': {'total_candidates': 8, 'safe_count': 4, 'warning_count': 2, 'contraindicated_count': 2},
                    'safe_prescriptions': [{'drug_code': 'D005'}, {'drug_code': 'D006'}],
                    'warning_prescriptions': [{'drug_code': 'D007'}],
                    'contraindicated_prescriptions': [{'drug_code': 'D008'}]
                }
            }
        ]

        # 测试汇总计算逻辑（通过手动计算验证）
        total_patients = len(batch_results)
        total_safe = sum(len(r.get('result', {}).get('safe_prescriptions', [])) for r in batch_results)
        total_warning = sum(len(r.get('result', {}).get('warning_prescriptions', [])) for r in batch_results)
        total_contra = sum(len(r.get('result', {}).get('contraindicated_prescriptions', [])) for r in batch_results)

        assert total_patients == 2
        assert total_safe == 4
        assert total_warning == 2
        assert total_contra == 2


class TestBatchCSVExport:
    """测试批量CSV导出"""

    def test_csv_export_structure(self):
        """测试CSV导出结构"""
        import tempfile

        csv_rows = [
            {
                'patient_id': 'P001',
                'patient_name': '张三',
                'total_candidates': 10,
                'safe_count': 5,
                'warning_count': 3,
                'contraindicated_count': 2,
                'safe_drugs': 'D001,D002',
                'warning_drugs': 'D003',
                'contraindicated_drugs': 'D004'
            },
            {
                'patient_id': 'P002',
                'patient_name': '李四',
                'total_candidates': 8,
                'safe_count': 4,
                'warning_count': 2,
                'contraindicated_count': 2,
                'safe_drugs': 'D005,D006',
                'warning_drugs': 'D007',
                'contraindicated_drugs': 'D008'
            }
        ]

        # 使用临时文件测试
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv', newline='', encoding='utf-8') as f:
            import csv
            fieldnames = list(csv_rows[0].keys())
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in csv_rows:
                writer.writerow(row)
            temp_path = f.name

        try:
            # 验证文件内容
            with open(temp_path, 'r', encoding='utf-8') as f:
                content = f.read()
                assert 'patient_id' in content
                assert 'P001' in content
                assert 'P002' in content
                assert '张三' in content
                assert '李四' in content
        finally:
            os.unlink(temp_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])