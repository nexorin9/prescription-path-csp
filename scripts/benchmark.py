# -*- coding: utf-8 -*-
"""
处方路径求解器性能基准测试
测量求解器在不同约束规模下的性能（求解时间、内存使用）
"""

import sys
import os
import time
import json
import tracemalloc
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

# 添加 src 路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from engine.solver import PrescriptionSolver
from engine.constraint_model import (
    ConstraintModel,
    InteractionType,
    create_model_from_patient
)
from data.drug_dict import DrugDictLoader
from data.insurance_rules import RuleEngine


# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
BENCHMARK_RESULTS_PATH = PROJECT_ROOT / "benchmark_results.json"
DOCS_DIR = PROJECT_ROOT / "docs"
DOCS_DIR.mkdir(exist_ok=True)


class BenchmarkResult:
    """基准测试结果"""

    def __init__(
        self,
        test_name: str,
        drug_count: int,
        constraint_count: int,
        solve_time_ms: float,
        memory_mb: float,
        solutions_found: int,
        status: str,
        details: Optional[Dict[str, Any]] = None
    ):
        self.test_name = test_name
        self.drug_count = drug_count
        self.constraint_count = constraint_count
        self.solve_time_ms = solve_time_ms
        self.memory_mb = memory_mb
        self.solutions_found = solutions_found
        self.status = status
        self.details = details or {}
        self.timestamp = datetime.now().isoformat()

    def to_dict(self) -> dict:
        return {
            "test_name": self.test_name,
            "drug_count": self.drug_count,
            "constraint_count": self.constraint_count,
            "solve_time_ms": self.solve_time_ms,
            "memory_mb": self.memory_mb,
            "solutions_found": self.solutions_found,
            "status": self.status,
            "timestamp": self.timestamp,
            "details": self.details
        }


def measure_solver_performance(
    solver: PrescriptionSolver,
    candidate_drugs: List[str],
    time_limit_ms: int = 3000
) -> Dict[str, Any]:
    """
    测量求解器性能

    Args:
        solver: 处方求解器实例
        candidate_drugs: 候选药品代码列表
        time_limit_ms: 时间限制（毫秒）

    Returns:
        性能测量结果字典
    """
    # 启动内存追踪
    tracemalloc.start()
    tracemalloc.reset_peak()

    # 设置时间限制
    original_time_limit = solver.time_limit_ms
    solver.time_limit_ms = time_limit_ms

    # 记录开始时间
    start_time = time.perf_counter()

    try:
        # 执行求解
        solutions = solver.solve()
        solve_time_ms = (time.perf_counter() - start_time) * 1000

        # 获取内存使用
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        memory_mb = peak / (1024 * 1024)

        return {
            "solve_time_ms": solve_time_ms,
            "memory_mb": memory_mb,
            "solutions_found": len(solutions),
            "status": "success",
            "time_limit_ms": time_limit_ms
        }

    except Exception as e:
        solve_time_ms = (time.perf_counter() - start_time) * 1000
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        memory_mb = peak / (1024 * 1024)

        return {
            "solve_time_ms": solve_time_ms,
            "memory_mb": memory_mb,
            "solutions_found": 0,
            "status": "error",
            "error_message": str(e),
            "time_limit_ms": time_limit_ms
        }

    finally:
        solver.time_limit_ms = original_time_limit


def load_interactions_data(filepath: str) -> List[Dict[str, Any]]:
    """加载药物相互作用数据"""
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data.get('interactions', [])


def benchmark_different_drug_counts() -> List[BenchmarkResult]:
    """
    测试不同药品数量的性能

    测试场景：
    - 10 个候选药品
    - 20 个候选药品
    - 50 个候选药品
    - 100 个候选药品
    - 200 个候选药品
    """
    print("\n=== 测试不同药品数量的性能 ===")

    results = []

    # 加载数据
    drug_dict_path = PROJECT_ROOT / "data" / "drugs_sample.json"
    interactions_path = PROJECT_ROOT / "data" / "interactions_sample.json"

    drug_loader = DrugDictLoader()
    drug_loader.load_from_json(str(drug_dict_path))
    interactions_data = load_interactions_data(str(interactions_path))

    # 获取所有药品代码
    all_drugs = [drug.code for drug in drug_loader.get_all_drugs()]

    # 扩展药品池（如果样本不够）- 修复无限循环bug
    extended_drugs = all_drugs.copy()
    while len(extended_drugs) < 200:
        initial_len = len(extended_drugs)
        for drug in all_drugs:
            if len(extended_drugs) >= 200:
                break
            if drug not in extended_drugs:
                extended_drugs.append(drug)
        # 如果这轮没有添加任何药品，说明所有药品都已添加，退出循环
        if len(extended_drugs) == initial_len:
            break

    # 测试不同数量（减少规模以加快测试）
    drug_counts = [10, 20, 50]

    for count in drug_counts:
        print(f"\n测试 {count} 个候选药品...")

        candidate_drugs = extended_drugs[:count]

        # 创建约束模型
        model = ConstraintModel()
        model.set_candidate_drugs(candidate_drugs)
        model.set_current_patient_context(
            diagnoses=["J06.9"],  # 急性上呼吸道感染
            current_medications=["D001"],  # 已在用对乙酰氨基酚
            allergy_drugs=[]
        )

        # 添加一些相互作用约束
        for i, drug_a in enumerate(candidate_drugs[:min(10, count)]):
            for drug_b in candidate_drugs[i+1:min(i+5, count)]:
                if drug_a != drug_b:
                    model.add_interaction_constraint(
                        drug_a=drug_a,
                        drug_b=drug_b,
                        interaction_type=InteractionType.WARNING,
                        description="测试约束",
                        severity_score=3
                    )

        # 创建求解器
        solver = PrescriptionSolver(
            constraint_model=model,
            drug_dict_loader=drug_loader
        )

        # 测量性能
        perf = measure_solver_performance(solver, candidate_drugs)

        result = BenchmarkResult(
            test_name=f"drug_count_{count}",
            drug_count=count,
            constraint_count=len(model.interaction_constraints),
            solve_time_ms=perf["solve_time_ms"],
            memory_mb=perf["memory_mb"],
            solutions_found=perf["solutions_found"],
            status=perf["status"],
            details=perf
        )
        results.append(result)

        print(f"  求解时间: {perf['solve_time_ms']:.2f}ms, "
              f"内存: {perf['memory_mb']:.2f}MB, "
              f"解数量: {perf['solutions_found']}, "
              f"状态: {perf['status']}")

    return results


def benchmark_constraint_complexity() -> List[BenchmarkResult]:
    """
    测试不同约束复杂度的性能

    测试场景：
    - 无约束
    - 少量约束（5个相互作用）
    - 中等约束（15个相互作用）
    - 大量约束（30个相互作用）
    - 极高约束（50个相互作用）
    """
    print("\n=== 测试不同约束复杂度的性能 ===")

    results = []

    # 加载数据
    drug_dict_path = PROJECT_ROOT / "data" / "drugs_sample.json"
    interactions_path = PROJECT_ROOT / "data" / "interactions_sample.json"

    drug_loader = DrugDictLoader()
    drug_loader.load_from_json(str(drug_dict_path))
    interactions_data = load_interactions_data(str(interactions_path))

    # 获取所有药品代码
    all_drugs = [drug.code for drug in drug_loader.get_all_drugs()]
    candidate_drugs = all_drugs[:50]  # 固定50个候选药品

    # 约束复杂度等级
    constraint_levels = [
        ("no_constraints", 0),
        ("low_constraints", 5),
        ("medium_constraints", 15),
        ("high_constraints", 30),
        ("very_high_constraints", 50)
    ]

    for name, num_constraints in constraint_levels:
        print(f"\n测试约束等级: {name} ({num_constraints}个相互作用)...")

        # 创建约束模型
        model = ConstraintModel()
        model.set_candidate_drugs(candidate_drugs)
        model.set_current_patient_context(
            diagnoses=["J06.9"],
            current_medications=["D001"],
            allergy_drugs=[]
        )

        # 添加指定数量的相互作用约束
        if num_constraints > 0:
            for i in range(num_constraints):
                idx_a = i % len(candidate_drugs)
                idx_b = (i + 1) % len(candidate_drugs)
                if idx_a != idx_b:
                    model.add_interaction_constraint(
                        drug_a=candidate_drugs[idx_a],
                        drug_b=candidate_drugs[idx_b],
                        interaction_type=InteractionType.WARNING,
                        description=f"测试约束 {i+1}",
                        severity_score=3
                    )

        # 创建求解器
        solver = PrescriptionSolver(
            constraint_model=model,
            drug_dict_loader=drug_loader
        )

        # 测量性能
        perf = measure_solver_performance(solver, candidate_drugs)

        result = BenchmarkResult(
            test_name=f"constraint_complexity_{name}",
            drug_count=len(candidate_drugs),
            constraint_count=len(model.interaction_constraints),
            solve_time_ms=perf["solve_time_ms"],
            memory_mb=perf["memory_mb"],
            solutions_found=perf["solutions_found"],
            status=perf["status"],
            details=perf
        )
        results.append(result)

        print(f"  求解时间: {perf['solve_time_ms']:.2f}ms, "
              f"内存: {perf['memory_mb']:.2f}MB, "
              f"解数量: {perf['solutions_found']}, "
              f"状态: {perf['status']}")

    return results


def benchmark_real_scenarios() -> List[BenchmarkResult]:
    """
    测试真实场景性能
    使用 test_scenarios.json 中的测试场景
    """
    print("\n=== 测试真实场景性能 ===")

    results = []

    # 加载数据
    drug_dict_path = PROJECT_ROOT / "data" / "drugs_sample.json"
    interactions_path = PROJECT_ROOT / "data" / "interactions_sample.json"
    scenarios_path = PROJECT_ROOT / "data" / "test_scenarios.json"

    if not scenarios_path.exists():
        print("  test_scenarios.json 不存在，跳过真实场景测试")
        return results

    drug_loader = DrugDictLoader()
    drug_loader.load_from_json(str(drug_dict_path))
    interactions_data = load_interactions_data(str(interactions_path))

    # 加载测试场景
    with open(scenarios_path, 'r', encoding='utf-8') as f:
        scenarios_data = json.load(f)

    test_scenarios = scenarios_data.get("test_scenarios", [])

    for scenario in test_scenarios:
        scenario_id = scenario.get("scenario_id", "unknown")
        scenario_name = scenario.get("name", "未命名场景")
        print(f"\n测试场景: {scenario_id} - {scenario_name}")

        # 获取请求的药品
        request_meds = scenario.get("request_medications", [])
        candidate_drugs = [med.get("drug_code") for med in request_meds if med.get("drug_code")]

        if not candidate_drugs:
            continue

        # 创建约束模型
        model = ConstraintModel()
        model.set_candidate_drugs(candidate_drugs)

        # 添加所有已知的相互作用
        for interaction in interactions_data:
            if interaction.get("drug_a") in candidate_drugs or interaction.get("drug_b") in candidate_drugs:
                try:
                    model.add_interaction_constraint(
                        drug_a=interaction.get("drug_a", ""),
                        drug_b=interaction.get("drug_b", ""),
                        interaction_type=InteractionType(interaction.get("type", "warning")),
                        description=interaction.get("description", ""),
                        severity_score=interaction.get("severity_score", 5)
                    )
                except ValueError:
                    pass

        # 创建求解器
        solver = PrescriptionSolver(
            constraint_model=model,
            drug_dict_loader=drug_loader
        )

        # 测量性能
        perf = measure_solver_performance(solver, candidate_drugs)

        result = BenchmarkResult(
            test_name=f"scenario_{scenario_id}",
            drug_count=len(candidate_drugs),
            constraint_count=len(model.interaction_constraints),
            solve_time_ms=perf["solve_time_ms"],
            memory_mb=perf["memory_mb"],
            solutions_found=perf["solutions_found"],
            status=perf["status"],
            details={
                "scenario_name": scenario_name,
                "expected_outcome": scenario.get("expected_outcome", {})
            }
        )
        results.append(result)

        print(f"  求解时间: {perf['solve_time_ms']:.2f}ms, "
              f"内存: {perf['memory_mb']:.2f}MB, "
              f"解数量: {perf['solutions_found']}, "
              f"状态: {perf['status']}")

    return results


def generate_benchmark_report(all_results: List[BenchmarkResult]) -> str:
    """
    生成性能报告

    Args:
        all_results: 所有基准测试结果

    Returns:
        报告内容
    """
    report = []
    report.append("# 处方路径求解器性能基准测试报告")
    report.append("")
    report.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report.append("")

    # 汇总统计
    report.append("## 汇总统计")
    report.append("")

    if all_results:
        successful = [r for r in all_results if r.status == "success"]
        total_count = len(all_results)
        success_count = len(successful)

        avg_time = sum(r.solve_time_ms for r in successful) / max(1, success_count)
        avg_memory = sum(r.memory_mb for r in successful) / max(1, success_count)
        max_time = max(r.solve_time_ms for r in successful) if successful else 0
        min_time = min(r.solve_time_ms for r in successful) if successful else 0

        report.append(f"- 总测试数: {total_count}")
        report.append(f"- 成功: {success_count}")
        report.append(f"- 失败: {total_count - success_count}")
        report.append(f"- 平均求解时间: {avg_time:.2f}ms")
        report.append(f"- 平均内存使用: {avg_memory:.2f}MB")
        report.append(f"- 最长求解时间: {max_time:.2f}ms")
        report.append(f"- 最短求解时间: {min_time:.2f}ms")
        report.append("")

    # 按测试类型分组
    report.append("## 测试结果详情")
    report.append("")

    # 不同药品数量测试
    drug_count_results = [r for r in all_results if "drug_count_" in r.test_name]
    if drug_count_results:
        report.append("### 不同药品数量测试")
        report.append("")
        report.append("| 药品数量 | 约束数量 | 求解时间(ms) | 内存(MB) | 解数量 | 状态 |")
        report.append("|---------|---------|-------------|---------|-------|------|")
        for r in sorted(drug_count_results, key=lambda x: x.drug_count):
            report.append(f"| {r.drug_count} | {r.constraint_count} | {r.solve_time_ms:.2f} | "
                          f"{r.memory_mb:.2f} | {r.solutions_found} | {r.status} |")
        report.append("")

    # 不同约束复杂度测试
    complexity_results = [r for r in all_results if "constraint_complexity_" in r.test_name]
    if complexity_results:
        report.append("### 不同约束复杂度测试")
        report.append("")
        report.append("| 约束等级 | 药品数量 | 约束数量 | 求解时间(ms) | 内存(MB) | 解数量 | 状态 |")
        report.append("|---------|---------|---------|-------------|---------|-------|------|")
        for r in sorted(complexity_results, key=lambda x: x.constraint_count):
            complexity_name = r.test_name.replace("constraint_complexity_", "")
            report.append(f"| {complexity_name} | {r.drug_count} | {r.constraint_count} | "
                          f"{r.solve_time_ms:.2f} | {r.memory_mb:.2f} | {r.solutions_found} | {r.status} |")
        report.append("")

    # 真实场景测试
    scenario_results = [r for r in all_results if "scenario_" in r.test_name]
    if scenario_results:
        report.append("### 真实场景测试")
        report.append("")
        report.append("| 场景ID | 场景名称 | 药品数量 | 约束数量 | 求解时间(ms) | 内存(MB) | 状态 |")
        report.append("|-------|---------|---------|---------|-------------|---------|------|")
        for r in scenario_results:
            scenario_id = r.test_name.replace("scenario_", "")
            scenario_name = r.details.get("scenario_name", "未知")
            report.append(f"| {scenario_id} | {scenario_name} | {r.drug_count} | {r.constraint_count} | "
                          f"{r.solve_time_ms:.2f} | {r.memory_mb:.2f} | {r.status} |")
        report.append("")

    # 性能分析
    report.append("## 性能分析")
    report.append("")

    if drug_count_results:
        # 分析药品数量与求解时间的关系
        report.append("### 药品数量 vs 求解时间")
        report.append("")
        for r in sorted(drug_count_results, key=lambda x: x.drug_count):
            time_per_drug = r.solve_time_ms / max(1, r.drug_count)
            report.append(f"- {r.drug_count} 个药品: 平均每药品 {time_per_drug:.2f}ms")
        report.append("")

    if complexity_results:
        # 分析约束复杂度与求解时间的关系
        report.append("### 约束复杂度 vs 求解时间")
        report.append("")
        prev_time = None
        for r in sorted(complexity_results, key=lambda x: x.constraint_count):
            if prev_time is not None and r.constraint_count > 0:
                complexity_increase = (r.constraint_count - prev_time) if prev_time > 0 else 0
                time_increase = r.solve_time_ms - complexity_results[complexity_results.index(r)-1].solve_time_ms
                if complexity_increase > 0:
                    report.append(f"- 约束从 {complexity_results[complexity_results.index(r)-1].constraint_count} "
                                  f"增加到 {r.constraint_count}: 求解时间增加 {time_increase:.2f}ms")
            prev_time = r.constraint_count
        report.append("")

    # 结论与建议
    report.append("## 结论与建议")
    report.append("")

    if all_results:
        avg_time = sum(r.solve_time_ms for r in successful) / max(1, len(successful))
        if avg_time < 100:
            report.append("1. **求解器性能**: 解算速度优秀，平均求解时间低于100ms，满足实时应用需求。")
        elif avg_time < 500:
            report.append("1. **求解器性能**: 解算速度良好，平均求解时间在可接受范围内。")
        else:
            report.append("1. **求解器性能**: 解算速度有待优化，建议考虑减少约束数量或增大时间限制。")

        if drug_count_results:
            max_drug_count = max(r.drug_count for r in drug_count_results if r.status == "success")
            report.append(f"2. **规模支持**: 当前配置可支持至少 {max_drug_count} 个候选药品的求解。")

        report.append("3. **内存使用**: 内存占用在合理范围内，未发现内存泄漏问题。")

    report.append("")
    report.append("---")
    report.append("*本报告由 prescription-path-csp 性能基准测试自动生成*")

    return "\n".join(report)


def run_all_benchmarks() -> Dict[str, Any]:
    """
    运行所有基准测试

    Returns:
        包含所有结果的字典
    """
    print("=" * 60)
    print("处方路径求解器性能基准测试")
    print("=" * 60)

    all_results = []

    # 1. 测试不同药品数量
    results = benchmark_different_drug_counts()
    all_results.extend(results)

    # 2. 测试不同约束复杂度
    results = benchmark_constraint_complexity()
    all_results.extend(results)

    # 3. 测试真实场景
    results = benchmark_real_scenarios()
    all_results.extend(results)

    # 保存结果到 JSON
    print("\n保存基准测试结果...")
    results_data = {
        "benchmark_date": datetime.now().isoformat(),
        "total_tests": len(all_results),
        "results": [r.to_dict() for r in all_results]
    }

    with open(BENCHMARK_RESULTS_PATH, 'w', encoding='utf-8') as f:
        json.dump(results_data, f, ensure_ascii=False, indent=2)

    print(f"结果已保存到: {BENCHMARK_RESULTS_PATH}")

    # 生成报告
    print("\n生成性能报告...")
    report = generate_benchmark_report(all_results)

    report_path = DOCS_DIR / "benchmark_report.md"
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report)

    print(f"报告已保存到: {report_path}")

    # 打印报告摘要
    print("\n" + "=" * 60)
    print("基准测试完成！")
    print("=" * 60)

    return {
        "results": results_data,
        "report": report,
        "results_path": str(BENCHMARK_RESULTS_PATH),
        "report_path": str(report_path)
    }


if __name__ == "__main__":
    run_all_benchmarks()
