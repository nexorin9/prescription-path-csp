# -*- coding: utf-8 -*-
"""
数据验证脚本
检查数据完整性和一致性
"""

import json
import yaml
import sys
from pathlib import Path

def validate_drugs(data_dir: Path) -> dict:
    """验证药品数据"""
    with open(data_dir / "drugs_sample.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    drugs = data.get("drugs", [])
    drug_codes = set()

    errors = []
    warnings = []

    for drug in drugs:
        code = drug.get("code", "")
        name = drug.get("name", "")

        if not code:
            errors.append(f"药品缺少代码: {drug}")
            continue

        if code in drug_codes:
            errors.append(f"药品代码重复: {code}")
        drug_codes.add(code)

        if not name:
            errors.append(f"药品 {code} 缺少名称")

    # 检查药品数量
    drug_count = len(drugs)
    if drug_count < 50:
        warnings.append(f"药品数量为 {drug_count}，少于建议的50种")

    return {
        "valid": len(errors) == 0,
        "drug_count": drug_count,
        "errors": errors,
        "warnings": warnings
    }

def validate_interactions(data_dir: Path) -> dict:
    """验证药物相互作用数据"""
    with open(data_dir / "interactions_sample.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    interactions = data.get("interactions", [])
    interaction_pairs = set()

    errors = []
    warnings = []

    for interaction in interactions:
        drug_a = interaction.get("drug_a", "")
        drug_b = interaction.get("drug_b", "")
        interaction_type = interaction.get("type", "")

        if not drug_a or not drug_b:
            errors.append(f"相互作用缺少药品代码: {interaction}")
            continue

        # 检查配对是否重复（忽略顺序）
        pair = tuple(sorted([drug_a, drug_b]))
        if pair in interaction_pairs:
            errors.append(f"重复的相互作用配对: {drug_a} - {drug_b}")
        interaction_pairs.add(pair)

        if interaction_type not in ["contraindicated", "warning", "caution"]:
            errors.append(f"未知的相互作用类型: {interaction_type}")

    # 检查数量
    interaction_count = len(interactions)
    if interaction_count < 30:
        warnings.append(f"相互作用数量为 {interaction_count}，少于建议的30组")

    return {
        "valid": len(errors) == 0,
        "interaction_count": interaction_count,
        "errors": errors,
        "warnings": warnings
    }

def validate_patients(data_dir: Path) -> dict:
    """验证患者数据"""
    with open(data_dir / "patients_sample.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    patients = data.get("patients", [])

    errors = []
    warnings = []

    for patient in patients:
        patient_id = patient.get("id", "")

        if not patient_id:
            errors.append(f"患者缺少ID: {patient}")
            continue

        diagnoses = patient.get("diagnoses", [])
        allergies = patient.get("allergies", [])
        current_meds = patient.get("current_medications", [])

        # 检查过敏药物是否在当前用药中
        allergy_codes = {a.get("drug_code") for a in allergies if a.get("drug_code")}
        current_med_codes = {m.get("drug_code") for m in current_meds if m.get("drug_code")}

        overlap = allergy_codes & current_med_codes
        if overlap:
            warnings.append(f"患者 {patient_id} 的过敏药物也在当前用药中: {overlap}")

    patient_count = len(patients)
    if patient_count < 5:
        warnings.append(f"患者数量为 {patient_count}，少于建议的5个")

    return {
        "valid": len(errors) == 0,
        "patient_count": patient_count,
        "errors": errors,
        "warnings": warnings
    }

def validate_insurance_rules(data_dir: Path) -> dict:
    """验证医保规则数据"""
    with open(data_dir / "insurance_rules_sample.yaml", "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    rules = data.get("insurance_rules", [])

    errors = []
    warnings = []

    for rule in rules:
        rule_id = rule.get("rule_id", "")

        if not rule_id:
            errors.append(f"规则缺少ID: {rule}")
            continue

        rule_type = rule.get("rule_type", "")
        if rule_type not in ["hard_constraint", "soft_constraint"]:
            warnings.append(f"规则 {rule_id} 类型为 {rule_type}，非标准类型")

    rule_count = len(rules)
    if rule_count < 20:
        warnings.append(f"规则数量为 {rule_count}，少于建议的20条")

    return {
        "valid": len(errors) == 0,
        "rule_count": rule_count,
        "errors": errors,
        "warnings": warnings
    }

def validate_test_scenarios(data_dir: Path) -> dict:
    """验证测试场景数据"""
    with open(data_dir / "test_scenarios.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    scenarios = data.get("test_scenarios", [])

    errors = []
    warnings = []

    for scenario in scenarios:
        scenario_id = scenario.get("scenario_id", "")

        if not scenario_id:
            errors.append(f"测试场景缺少ID: {scenario}")
            continue

        request_meds = scenario.get("request_medications", [])
        if not request_meds:
            warnings.append(f"测试场景 {scenario_id} 没有请求的药物")

    scenario_count = len(scenarios)
    if scenario_count < 10:
        warnings.append(f"测试场景数量为 {scenario_count}，少于建议的10个")

    return {
        "valid": len(errors) == 0,
        "scenario_count": scenario_count,
        "errors": errors,
        "warnings": warnings
    }

def main():
    project_root = Path(__file__).parent.parent
    data_dir = project_root / "data"

    print("=" * 60)
    print("数据验证报告")
    print("=" * 60)

    # 验证所有数据文件
    validators = [
        ("药品字典", validate_drugs),
        ("药物相互作用", validate_interactions),
        ("患者档案", validate_patients),
        ("医保规则", validate_insurance_rules),
        ("测试场景", validate_test_scenarios),
    ]

    all_valid = True
    for name, validator in validators:
        print(f"\n验证 {name}...")
        result = validator(data_dir)

        if result["valid"]:
            print(f"  ✓ 验证通过")
        else:
            print(f"  ✗ 验证失败")
            all_valid = False

        print(f"  数量: {result.get(f'{name[:2]}_count', result.get(f'{name[:4]}_count', 'N/A'))}")

        if result["errors"]:
            print(f"  错误:")
            for error in result["errors"]:
                print(f"    - {error}")

        if result["warnings"]:
            print(f"  警告:")
            for warning in result["warnings"]:
                print(f"    - {warning}")

    print("\n" + "=" * 60)
    if all_valid:
        print("所有验证通过！")
        return 0
    else:
        print("存在错误，请修复后重试")
        return 1

if __name__ == "__main__":
    sys.exit(main())