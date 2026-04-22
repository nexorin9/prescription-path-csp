# -*- coding: utf-8 -*-
"""
系统自检脚本
验证所有组件（数据加载、约束建模、求解器、API）是否正常工作
"""

import sys
import os
import json
import time
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional, Tuple

# 添加 src 路径以便导入
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

# 颜色定义
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"
BOLD = "\033[1m"


def print_header(text: str) -> None:
    """打印标题"""
    print(f"\n{BOLD}{BLUE}{'=' * 60}{RESET}")
    print(f"{BOLD}{BLUE}{text}{RESET}")
    print(f"{BOLD}{BLUE}{'=' * 60}{RESET}\n")


def print_success(text: str) -> None:
    """打印成功信息"""
    print(f"{GREEN}✓ {text}{RESET}")


def print_error(text: str) -> None:
    """打印错误信息"""
    print(f"{RED}✗ {text}{RESET}")


def print_warning(text: str) -> None:
    """打印警告信息"""
    print(f"{YELLOW}⚠ {text}{RESET}")


def print_info(text: str) -> None:
    """打印信息"""
    print(f"  {text}")


class HealthCheckResult:
    """健康检查结果"""

    def __init__(self, name: str):
        self.name = name
        self.passed = False
        self.error_message = ""
        self.warning_message = ""
        self.details = {}

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "passed": self.passed,
            "error_message": self.error_message,
            "warning_message": self.warning_message,
            "details": self.details
        }


def check_data_loading() -> HealthCheckResult:
    """
    检查数据加载
    验证所有数据文件能否正常加载
    """
    result = HealthCheckResult("数据加载")

    try:
        from data.drug_dict import DrugDictLoader
        from data.drug_interaction import InteractionDictLoader
        from data.patient import PatientProfileLoader
        from data.insurance_rules import RuleEngine

        data_dir = project_root / "data"
        errors = []

        # 检查药品字典
        print_info("检查药品字典...")
        try:
            drug_loader = DrugDictLoader()
            drug_loader.load_from_json(str(data_dir / "drugs_sample.json"))
            drug_count = len(drug_loader.drugs)
            if drug_count < 20:
                errors.append(f"药品数量不足: {drug_count} < 20")
            else:
                print_info(f"  药品字典加载成功: {drug_count} 种药品")
                result.details["drug_count"] = drug_count
        except Exception as e:
            errors.append(f"药品字典加载失败: {e}")

        # 检查相互作用数据
        print_info("检查药物相互作用数据...")
        try:
            interaction_loader = InteractionDictLoader()
            interaction_loader.load_from_json(str(data_dir / "interactions_sample.json"))
            interaction_count = len(interaction_loader.interactions)
            if interaction_count < 5:
                errors.append(f"相互作用数量不足: {interaction_count} < 5")
            else:
                print_info(f"  相互作用数据加载成功: {interaction_count} 组")
                result.details["interaction_count"] = interaction_count
        except Exception as e:
            errors.append(f"相互作用数据加载失败: {e}")

        # 检查患者数据
        print_info("检查患者数据...")
        try:
            patient_loader = PatientProfileLoader()
            patient_loader.load_from_json(str(data_dir / "patients_sample.json"))
            patient_count = len(patient_loader.patients)
            if patient_count < 1:
                errors.append(f"患者数量不足: {patient_count} < 1")
            else:
                print_info(f"  患者数据加载成功: {patient_count} 个患者")
                result.details["patient_count"] = patient_count
        except Exception as e:
            errors.append(f"患者数据加载失败: {e}")

        # 检查医保规则
        print_info("检查医保规则...")
        try:
            rule_engine = RuleEngine()
            rule_engine.load_from_yaml(str(data_dir / "insurance_rules_sample.yaml"))
            rule_count = len(rule_engine.all_rules)
            if rule_count < 5:
                errors.append(f"规则数量不足: {rule_count} < 5")
            else:
                print_info(f"  医保规则加载成功: {rule_count} 条规则")
                result.details["rule_count"] = rule_count
        except Exception as e:
            errors.append(f"医保规则加载失败: {e}")

        if errors:
            result.error_message = "; ".join(errors)
            result.passed = False
        else:
            result.passed = True
            print_success("数据加载检查通过")

    except ImportError as e:
        result.error_message = f"模块导入失败: {e}"
        result.passed = False

    return result


def check_constraint_model() -> HealthCheckResult:
    """
    检查约束模型
    验证约束建模引擎能否正常工作
    """
    result = HealthCheckResult("约束建模引擎")

    try:
        from engine.constraint_model import (
            ConstraintModel,
            PrescriptionVariable,
            InteractionType,
            DrugInteractionConstraint,
            DosageConstraint,
            create_model_from_patient
        )
        from data.drug_dict import DrugDictLoader
        from data.drug_interaction import InteractionDictLoader
        from data.insurance_rules import RuleEngine

        data_dir = project_root / "data"

        print_info("加载测试数据...")
        drug_loader = DrugDictLoader()
        drug_loader.load_from_json(str(data_dir / "drugs_sample.json"))

        interaction_loader = InteractionDictLoader()
        interaction_loader.load_from_json(str(data_dir / "interactions_sample.json"))

        rule_engine = RuleEngine()
        rule_engine.load_from_yaml(str(data_dir / "insurance_rules_sample.yaml"))

        # 准备参数
        diagnoses = ["J06.9"]
        allergies = ["D001"]
        current_medications = ["D002"]
        drug_interactions = [
            {
                "drug_a": ia.drug_a,
                "drug_b": ia.drug_b,
                "type": ia.interaction_type.value if hasattr(ia.interaction_type, 'value') else str(ia.interaction_type),
                "description": ia.description,
                "severity_score": ia.severity_score
            }
            for ia in interaction_loader.interactions
        ]
        insurance_rules = {}
        for drug_code, restriction in rule_engine.drug_restrictions.items():
            insurance_rules[drug_code] = {
                "max_dose_per_day": restriction.max_dose_per_day,
                "max_duration_days": restriction.max_duration_days,
                "requires_prior_auth": restriction.requires_prior_auth
            }

        print_info("构建约束模型...")
        model = create_model_from_patient(
            diagnoses=diagnoses,
            allergies=allergies,
            current_medications=current_medications,
            drug_interactions=drug_interactions,
            insurance_rules=insurance_rules
        )

        if model is None:
            result.error_message = "约束模型创建失败"
            result.passed = False
            return result

        stats = model.to_dict()
        print_info(f"  模型变量数量: {stats['variables_count']}")
        print_info(f"  相互作用约束: {stats['interaction_constraints_count']}")
        print_info(f"  过敏约束: {stats['allergy_constraints_count']}")
        print_info(f"  医保约束: {stats['insurance_constraints_count']}")

        result.details["variable_count"] = stats['variables_count']
        result.details["interaction_count"] = stats['interaction_constraints_count']

        # 验证模型结构
        if stats['variables_count'] == 0:
            result.warning_message = "模型变量数量为0（可能是测试数据问题）"

        result.passed = True
        print_success("约束建模引擎检查通过")

    except ImportError as e:
        result.error_message = f"模块导入失败: {e}"
        result.passed = False
    except Exception as e:
        result.error_message = f"检查失败: {e}"
        result.passed = False

    return result


def check_solver() -> HealthCheckResult:
    """
    检查求解器
    验证 CP-SAT 求解器能否正常工作
    """
    result = HealthCheckResult("CP-SAT 求解器")

    try:
        from engine.solver import PrescriptionSolver
        from engine.constraint_model import create_model_from_patient
        from data.drug_dict import DrugDictLoader
        from data.drug_interaction import InteractionDictLoader
        from data.insurance_rules import RuleEngine

        data_dir = project_root / "data"

        print_info("加载测试数据...")
        drug_loader = DrugDictLoader()
        drug_loader.load_from_json(str(data_dir / "drugs_sample.json"))

        interaction_loader = InteractionDictLoader()
        interaction_loader.load_from_json(str(data_dir / "interactions_sample.json"))

        rule_engine = RuleEngine()
        rule_engine.load_from_yaml(str(data_dir / "insurance_rules_sample.yaml"))

        # 准备参数
        diagnoses = ["J06.9"]
        allergies = []
        current_medications = []
        drug_interactions = [
            {
                "drug_a": ia.drug_a,
                "drug_b": ia.drug_b,
                "type": ia.interaction_type.value if hasattr(ia.interaction_type, 'value') else str(ia.interaction_type),
                "description": ia.description,
                "severity_score": ia.severity_score
            }
            for ia in interaction_loader.interactions
        ]
        insurance_rules = {}
        for drug_code, restriction in rule_engine.drug_restrictions.items():
            insurance_rules[drug_code] = {
                "max_dose_per_day": restriction.max_dose_per_day,
                "max_duration_days": restriction.max_duration_days,
                "requires_prior_auth": restriction.requires_prior_auth
            }

        # 创建约束模型
        print_info("构建约束模型...")
        constraint_model = create_model_from_patient(
            diagnoses=diagnoses,
            allergies=allergies,
            current_medications=current_medications,
            drug_interactions=drug_interactions,
            insurance_rules=insurance_rules
        )

        if constraint_model is None:
            result.error_message = "约束模型创建失败"
            result.passed = False
            return result

        # 创建求解器
        print_info("创建求解器...")
        solver = PrescriptionSolver(
            constraint_model=constraint_model,
            drug_dict_loader=drug_loader,
            rule_engine=rule_engine
        )
        solver.time_limit_ms = 5000
        solver.num_solutions = 3

        # 执行求解
        print_info("执行求解...")
        start_time = time.time()
        solutions = solver.solve()
        solve_time = time.time() - start_time

        print_info(f"  求解时间: {solve_time:.3f}秒")
        print_info(f"  解数量: {len(solutions)}")
        result.details["solve_time"] = round(solve_time, 3)
        result.details["solution_count"] = len(solutions)

        if len(solutions) == 0:
            result.warning_message = "求解器返回0个解（可能无安全处方，这是正常的）"
            result.passed = True
            print_warning("求解器返回0个解（可能无安全处方）")
        else:
            result.passed = True
            print_success(f"CP-SAT 求解器检查通过，找到 {len(solutions)} 个解")

    except ImportError as e:
        result.error_message = f"模块导入失败: {e}"
        result.passed = False
    except Exception as e:
        result.error_message = f"检查失败: {e}"
        result.passed = False

    return result


def check_api() -> HealthCheckResult:
    """
    检查 API 服务
    验证 Web API 服务能否正常响应
    注意：API 服务是可选的，未运行不会导致整体检查失败
    """
    result = HealthCheckResult("Web API 服务")

    # 检查 API 服务是否在运行
    api_url = os.environ.get("API_URL", "http://localhost:3000")
    health_endpoint = f"{api_url}/api/health"

    print_info(f"检查 API 服务: {health_endpoint}")

    try:
        import urllib.request
        import urllib.error

        req = urllib.request.Request(health_endpoint)
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))
            print_info(f"  API 状态: {data.get('status', 'unknown')}")
            print_info(f"  API 版本: {data.get('version', 'unknown')}")
            result.details["api_status"] = data.get("status", "unknown")
            result.details["api_version"] = data.get("version", "unknown")
            result.passed = True
            print_success("Web API 服务检查通过")

    except urllib.error.URLError as e:
        # API 未运行是正常的，标记为警告但不失败
        result.warning_message = f"API 服务未运行（可选组件）: {e}"
        result.passed = True  # API 未运行不算失败
        print_warning(f"API 服务未运行（这是正常的，如果不需要启动服务）")
    except Exception as e:
        result.warning_message = f"API 检查失败（可选组件）: {e}"
        result.passed = True  # API 检查失败也不算失败
        print_warning(f"API 检查失败: {e}")

    return result


def run_health_checks() -> Tuple[bool, Dict[str, Any]]:
    """
    运行所有健康检查
    返回: (全部通过, 详细结果)
    """
    print_header("处方路径约束求解器 - 系统自检")

    checks = [
        ("数据加载", check_data_loading),
        ("约束建模引擎", check_constraint_model),
        ("CP-SAT 求解器", check_solver),
        ("Web API 服务", check_api),
    ]

    results = {}
    all_passed = True
    has_warnings = False

    for name, check_func in checks:
        print_header(f"检查: {name}")
        result = check_func()
        results[name] = result

        if not result.passed:
            all_passed = False

        if result.warning_message:
            has_warnings = True

    # 汇总报告
    print_header("健康检查汇总")
    for name, result in results.items():
        if result.passed:
            if result.warning_message:
                print_warning(f"{name}: 通过 (警告: {result.warning_message})")
            else:
                print_success(f"{name}: 通过")
        else:
            print_error(f"{name}: 失败")
            if result.error_message:
                print_info(f"  错误: {result.error_message}")

    # 保存详细报告
    logs_dir = project_root / "logs"
    logs_dir.mkdir(exist_ok=True)
    report_path = logs_dir / "health_check_report.json"

    report = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "overall_passed": all_passed,
        "has_warnings": has_warnings,
        "checks": {name: r.to_dict() for name, r in results.items()}
    }

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\n详细报告已保存到: {report_path}")

    if all_passed:
        print(f"\n{GREEN}{BOLD}所有检查通过！{RESET}")
    else:
        print(f"\n{RED}{BOLD}部分检查失败，请查看错误信息{RESET}")

    return all_passed, results


if __name__ == "__main__":
    passed, _ = run_health_checks()
    sys.exit(0 if passed else 1)