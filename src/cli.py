# -*- coding: utf-8 -*-
"""
处方路径约束求解器 — Python CLI 入口
prescription-path-csp command-line interface
"""

import argparse
import json
import os
import sys
import csv
import time
from typing import Dict, List, Any, Optional

# 添加 src 路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from data.drug_dict import DrugDictLoader
from data.patient import PatientProfileLoader, PatientProfile
from data.drug_interaction import InteractionDictLoader
from data.insurance_rules import RuleEngine
from data.patient_history import PatientHistoryLoader, PrescriptionPatternAnalyzer, PatternInsightGenerator
from data.rule_conflict_detector import RuleConflictDetector
from engine.constraint_model import create_model_from_patient
from engine.solver import PrescriptionSolver, solve_prescription
from engine.recommendation_engine import RecommendationEngine
from logging_config import get_logger, log_audit, log_solver_run, log_error


def load_patient_profile(patient_id: str, data_dir: str) -> Optional[PatientProfile]:
    """加载患者信息"""
    loader = PatientProfileLoader()
    filepath = os.path.join(data_dir, 'patients_sample.json')
    loader.load_from_json(filepath)
    return loader.get_patient(patient_id)


def load_drug_dict(data_dir: str) -> DrugDictLoader:
    """加载药品字典"""
    loader = DrugDictLoader()
    filepath = os.path.join(data_dir, 'drugs_sample.json')
    loader.load_from_json(filepath)
    return loader


def load_interactions(data_dir: str) -> List[Dict[str, Any]]:
    """加载药物相互作用数据"""
    filepath = os.path.join(data_dir, 'interactions_sample.json')
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data.get('interactions', [])


def load_rule_engine(data_dir: str) -> RuleEngine:
    """加载医保规则引擎"""
    engine = RuleEngine()
    yaml_path = os.path.join(data_dir, 'insurance_rules_sample.yaml')
    if os.path.exists(yaml_path):
        engine.load_from_yaml(yaml_path)
    else:
        engine.load_from_dict({})
    return engine


def run_solver(
    patient: PatientProfile,
    candidate_drugs: List[str],
    drug_dict_loader: DrugDictLoader,
    rule_engine: RuleEngine,
    interactions_data: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """运行求解器"""
    result = solve_prescription(
        patient=patient,
        candidate_drugs=candidate_drugs,
        drug_dict_loader=drug_dict_loader,
        rule_engine=rule_engine,
        interactions_data=interactions_data
    )
    return result


def print_results(result: Dict[str, Any], output_format: str = 'text') -> None:
    """打印结果到控制台"""
    if output_format == 'json':
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    summary = result.get('summary', {})
    print("=" * 60)
    print("处方路径分析结果")
    print("=" * 60)
    print(f"候选药品数: {summary.get('total_candidates', 0)}")
    print(f"安全药品数: {summary.get('safe_count', 0)}")
    print(f"警告药品数: {summary.get('warning_count', 0)}")
    print(f"禁忌药品数: {summary.get('contraindicated_count', 0)}")
    print()

    # 安全药品
    safe = result.get('safe_prescriptions', [])
    if safe:
        print("【安全药品】")
        for item in safe:
            code = item.get('drug_code', '')
            name = item.get('name', code)
            form = item.get('form', '')
            dose = item.get('dose', '')
            print(f"  • {code} {name} ({form}, {dose})")
        print()

    # 警告药品
    warning = result.get('warning_prescriptions', [])
    if warning:
        print("【警告药品】")
        for item in warning:
            code = item.get('drug_code', '')
            name = item.get('name', code)
            warnings = item.get('interaction_warnings', [])
            print(f"  ⚠ {code} {name}")
            for w in warnings:
                print(f"    - {w}")
        print()

    # 禁忌药品
    contra = result.get('contraindicated_prescriptions', [])
    if contra:
        print("【禁忌药品】")
        for item in contra:
            code = item.get('drug_code', '')
            name = item.get('name', code)
            contraindications = item.get('contraindicated_drugs', [])
            print(f"  ✗ {code} {name}")
            for c in contraindications:
                print(f"    - {c}")
        print()


def save_results(result: Dict[str, Any], output_file: str) -> None:
    """保存结果到 JSON 文件"""
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, ensure_ascii=False, indent=2, fp=f)
    print(f"结果已保存到: {output_file}")


def results_to_csv_row(result: Dict[str, Any], patient_id: str, patient_name: str) -> Dict[str, Any]:
    """将单个处方结果转换为 CSV 行"""
    summary = result.get('summary', {})
    safe = result.get('safe_prescriptions', [])
    warnings = result.get('warning_prescriptions', [])
    contra = result.get('contraindicated_prescriptions', [])

    return {
        'patient_id': patient_id,
        'patient_name': patient_name,
        'total_candidates': summary.get('total_candidates', 0),
        'safe_count': summary.get('safe_count', 0),
        'warning_count': summary.get('warning_count', 0),
        'contraindicated_count': summary.get('contraindicated_count', 0),
        'safe_drugs': ','.join([p.get('drug_code', '') for p in safe]),
        'warning_drugs': ','.join([p.get('drug_code', '') for p in warnings]),
        'contraindicated_drugs': ','.join([p.get('drug_code', '') for p in contra])
    }


def export_batch_to_csv(batch_results: List[Dict[str, Any]], output_file: str) -> None:
    """将批量结果导出为 CSV 文件"""
    import csv

    if not batch_results:
        return

    fieldnames = [
        'patient_id',
        'patient_name',
        'total_candidates',
        'safe_count',
        'warning_count',
        'contraindicated_count',
        'safe_drugs',
        'warning_drugs',
        'contraindicated_drugs'
    ]

    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for item in batch_results:
            writer.writerow(item)

    print(f"CSV 已导出到: {output_file}")


def process_batch(
    batch_input: List[Dict[str, Any]],
    drug_dict_loader: DrugDictLoader,
    interactions_data: List[Dict[str, Any]],
    rule_engine: RuleEngine,
    output_format: str = 'text'
) -> List[Dict[str, Any]]:
    """处理批量处方请求"""
    results = []

    for idx, request in enumerate(batch_input):
        patient_id = request.get('patient_id', f'BATCH_{idx+1:03d}')
        patient_name = request.get('patient_name', patient_id)

        # 构建患者对象
        from data.patient import PatientProfile, Diagnosis, AllergyRecord, CurrentMedication

        diagnoses = []
        for d in request.get('diagnoses', []):
            diagnoses.append(Diagnosis(
                code=d.get('code', ''),
                name=d.get('name', ''),
                is_chronic=d.get('is_chronic', False),
                is_contraindicated_drugs=d.get('is_contraindicated_drugs', [])
            ))

        allergies = []
        for a in request.get('allergies', []):
            allergies.append(AllergyRecord(
                drug_code=a.get('drug_code', ''),
                reaction_type=a.get('reaction_type', ''),
                severity=a.get('severity', 0)
            ))

        current_meds = []
        for m in request.get('current_medications', []):
            current_meds.append(CurrentMedication(
                drug_code=m.get('drug_code', ''),
                dose=m.get('dose', ''),
                frequency=m.get('frequency', ''),
                start_date=m.get('start_date', '')
            ))

        patient = PatientProfile(
            id=patient_id,
            name=patient_name,
            diagnoses=diagnoses,
            allergies=allergies,
            current_medications=current_meds
        )

        # 获取候选药品
        candidate_drugs = request.get('candidate_drugs')
        if not candidate_drugs:
            candidate_drugs = [d.code for d in drug_dict_loader.get_all_drugs()]

        # 运行求解器
        result = run_solver(
            patient=patient,
            candidate_drugs=candidate_drugs,
            drug_dict_loader=drug_dict_loader,
            rule_engine=rule_engine,
            interactions_data=interactions_data
        )

        result_with_patient = {
            'patient_id': patient_id,
            'patient_name': patient_name,
            'result': result
        }
        results.append(result_with_patient)

    return results


def print_batch_results_text(batch_results: List[Dict[str, Any]]) -> None:
    """打印批量结果（文本格式）"""
    print("=" * 70)
    print(f"批量处方检测结果 (共 {len(batch_results)} 条)")
    print("=" * 70)

    for idx, item in enumerate(batch_results, 1):
        patient_id = item.get('patient_id', '')
        patient_name = item.get('patient_name', '')
        result = item.get('result', {})

        print(f"\n【{idx}】患者: {patient_name} (ID: {patient_id})")
        print("-" * 50)

        summary = result.get('summary', {})
        print(f"  候选药品数: {summary.get('total_candidates', 0)}")
        print(f"  安全药品数: {summary.get('safe_count', 0)}")
        print(f"  警告药品数: {summary.get('warning_count', 0)}")
        print(f"  禁忌药品数: {summary.get('contraindicated_count', 0)}")

        # 安全药品
        safe = result.get('safe_prescriptions', [])
        if safe:
            safe_codes = [p.get('drug_code', '') for p in safe]
            print(f"  安全药品: {', '.join(safe_codes)}")

        # 警告药品
        warning = result.get('warning_prescriptions', [])
        if warning:
            warning_codes = [p.get('drug_code', '') for p in warning]
            print(f"  警告药品: {', '.join(warning_codes)}")

        # 禁忌药品
        contra = result.get('contraindicated_prescriptions', [])
        if contra:
            contra_codes = [p.get('drug_code', '') for p in contra]
            print(f"  禁忌药品: {', '.join(contra_codes)}")


def print_batch_summary(batch_results: List[Dict[str, Any]]) -> None:
    """打印批量检测汇总"""
    total_patients = len(batch_results)
    total_safe = sum(len(r.get('result', {}).get('safe_prescriptions', [])) for r in batch_results)
    total_warning = sum(len(r.get('result', {}).get('warning_prescriptions', [])) for r in batch_results)
    total_contra = sum(len(r.get('result', {}).get('contraindicated_prescriptions', [])) for r in batch_results)

    print("\n" + "=" * 70)
    print("批量检测汇总")
    print("=" * 70)
    print(f"  总患者数: {total_patients}")
    print(f"  安全药品总数: {total_safe}")
    print(f"  警告药品总数: {total_warning}")
    print(f"  禁忌药品总数: {total_contra}")


def cmd_batch(args) -> None:
    """处理 batch 命令"""
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(project_root, 'data')
    logger = get_logger()
    batch_start_time = time.time()

    # 加载数据
    drug_dict_loader = load_drug_dict(data_dir)
    interactions_data = load_interactions(data_dir)
    rule_engine = load_rule_engine(data_dir)

    # 读取批量请求文件
    input_file = args.input_file
    if not os.path.exists(input_file):
        print(f"错误: 输入文件不存在: {input_file}")
        sys.exit(1)

    with open(input_file, 'r', encoding='utf-8') as f:
        if input_file.endswith('.json'):
            batch_input = json.load(f)
        elif input_file.endswith('.yaml') or input_file.endswith('.yml'):
            import yaml
            batch_input = yaml.safe_load(f)
        else:
            print("错误: 输入文件必须是 JSON 或 YAML 格式")
            sys.exit(1)

    if not isinstance(batch_input, list):
        print("错误: 批量输入必须是数组格式")
        sys.exit(1)

    print(f"正在处理 {len(batch_input)} 条处方请求...")

    # 记录审计日志
    batch_id = f"batch_{int(time.time())}"
    log_audit(
        user_id="cli",
        user_name="命令行用户",
        action="batch",
        target_type="system",
        target_id=batch_id,
        details={
            "input_file": input_file,
            "batch_size": len(batch_input)
        }
    )

    # 处理批量请求
    try:
        batch_results = process_batch(
            batch_input=batch_input,
            drug_dict_loader=drug_dict_loader,
            interactions_data=interactions_data,
            rule_engine=rule_engine,
            output_format=args.output_format
        )
        batch_total_time_ms = (time.time() - batch_start_time) * 1000

        # 统计成功/失败数
        success_count = len(batch_results)
        error_count = 0

        # 记录批量处理日志
        logger.log_batch_process(
            batch_id=batch_id,
            total_count=len(batch_input),
            success_count=success_count,
            error_count=error_count,
            total_time_ms=batch_total_time_ms,
            status="success"
        )

    except Exception as e:
        import traceback
        batch_total_time_ms = (time.time() - batch_start_time) * 1000
        log_error(
            error_type=type(e).__name__,
            error_message=str(e),
            context={
                "batch_id": batch_id,
                "function": "cmd_batch"
            },
            stack_trace=traceback.format_exc()
        )
        logger.log_batch_process(
            batch_id=batch_id,
            total_count=len(batch_input),
            success_count=0,
            error_count=len(batch_input),
            total_time_ms=batch_total_time_ms,
            status="error"
        )
        raise

    # 输出结果
    if args.output_format == 'json':
        output_data = [
            {
                'patient_id': r['patient_id'],
                'patient_name': r['patient_name'],
                **r['result']
            }
            for r in batch_results
        ]
        print(json.dumps(output_data, ensure_ascii=False, indent=2))
    else:
        print_batch_results_text(batch_results)
        print_batch_summary(batch_results)

    # 保存结果
    if args.output:
        if args.output.endswith('.csv'):
            # CSV 导出
            csv_rows = [
                results_to_csv_row(r['result'], r['patient_id'], r['patient_name'])
                for r in batch_results
            ]
            export_batch_to_csv(csv_rows, args.output)
        else:
            # JSON 保存
            output_data = {
                'batch_size': len(batch_results),
                'results': [
                    {
                        'patient_id': r['patient_id'],
                        'patient_name': r['patient_name'],
                        **r['result']
                    }
                    for r in batch_results
                ]
            }
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(output_data, ensure_ascii=False, indent=2, fp=f)
            print(f"结果已保存到: {args.output}")


def get_all_drugs(drug_dict_loader: DrugDictLoader) -> List[Dict[str, str]]:
    """获取所有药品列表"""
    drugs = drug_dict_loader.get_all_drugs()
    return [
        {
            'code': d.code,
            'name': d.name,
            'form': d.form,
            'dose': d.dose,
            'manufacturer': d.manufacturer
        }
        for d in drugs
    ]


def check_interaction(
    drug_a: str,
    drug_b: str,
    interaction_loader: InteractionDictLoader,
    drug_dict_loader: DrugDictLoader
) -> Dict[str, Any]:
    """检查两种药物的相互作用"""
    result = {
        'drug_a': drug_a,
        'drug_b': drug_b,
        'has_interaction': False,
        'interaction_type': None,
        'description': None,
        'severity_score': 0
    }

    drug_a_name = drug_a
    drug_b_name = drug_b
    if drug_dict_loader:
        drug = drug_dict_loader.get_drug(drug_a)
        if drug:
            drug_a_name = drug.name
        drug = drug_dict_loader.get_drug(drug_b)
        if drug:
            drug_b_name = drug.name

    result['drug_a_name'] = drug_a_name
    result['drug_b_name'] = drug_b_name

    interactions = interaction_loader.find_interactions(drug_a)
    for interaction in interactions:
        if interaction.drug_b == drug_b:
            result['has_interaction'] = True
            result['interaction_type'] = interaction.interaction_type.value
            result['description'] = interaction.description
            result['severity_score'] = interaction.severity_score
            break

    return result


def cmd_prescribe(args) -> None:
    """处理 prescribe 命令"""
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(project_root, 'data')
    logger = get_logger()

    # 加载数据
    drug_dict_loader = load_drug_dict(data_dir)

    # 获取候选药品
    if args.diagnosis:
        # 根据诊断筛选药品（简化版：使用所有药品作为候选）
        candidate_drugs = [d.code for d in drug_dict_loader.get_all_drugs()]
    else:
        # 从命令行指定药品代码
        candidate_drugs = args.drugs if args.drugs else [d.code for d in drug_dict_loader.get_all_drugs()]

    # 获取患者信息
    patient_id = args.patient_id or 'P001'
    patient = load_patient_profile(patient_id, data_dir)

    if not patient:
        print(f"错误: 找不到患者 {patient_id}")
        if args.patient_id:
            sys.exit(1)
        # 如果没有指定患者，使用匿名患者
        patient = PatientProfile(
            id='anonymous',
            name='匿名用户',
            diagnoses=[],
            allergies=[],
            current_medications=[]
        )

    # 处理过敏参数
    if args.allergies:
        allergy_codes = args.allergies.split(',')
        for code in allergy_codes:
            if code not in [a.drug_code for a in patient.allergies]:
                from data.patient import AllergyRecord
                patient.allergies.append(AllergyRecord(
                    drug_code=code.strip(),
                    reaction_type='用户指定',
                    severity=5
                ))

    # 处理当前用药参数
    if args.current_meds:
        med_codes = args.current_meds.split(',')
        from data.patient import CurrentMedication
        for code in med_codes:
            if code not in patient.get_current_drug_codes():
                patient.current_medications.append(CurrentMedication(
                    drug_code=code.strip(),
                    dose='',
                    frequency='',
                    start_date=''
                ))

    # 打印患者信息
    print(f"患者: {patient.name} (ID: {patient.id})")
    if patient.diagnoses:
        print(f"诊断: {', '.join([d.name for d in patient.diagnoses])}")
    if patient.allergies:
        print(f"过敏: {', '.join([a.drug_code for a in patient.allergies])}")
    if patient.current_medications:
        print(f"当前用药: {', '.join(patient.get_current_drug_codes())}")
    print()

    # 加载其他数据
    interactions_data = load_interactions(data_dir)
    rule_engine = load_rule_engine(data_dir)

    # 记录审计日志
    log_audit(
        user_id="cli",
        user_name="命令行用户",
        action="prescribe",
        target_type="patient",
        target_id=patient.id,
        details={
            "diagnoses": [d.code for d in patient.diagnoses],
            "allergies": [a.drug_code for a in patient.allergies],
            "current_medications": patient.get_current_drug_codes(),
            "candidate_drugs_count": len(candidate_drugs)
        }
    )

    # 运行求解器
    solve_start_time = time.time()
    try:
        result = run_solver(
            patient=patient,
            candidate_drugs=candidate_drugs,
            drug_dict_loader=drug_dict_loader,
            rule_engine=rule_engine,
            interactions_data=interactions_data
        )
        solve_time_ms = (time.time() - solve_start_time) * 1000

        # 记录求解器运行日志
        summary = result.get("summary", {})
        log_solver_run(
            patient_id=patient.id,
            patient_name=patient.name,
            diagnoses=[d.code for d in patient.diagnoses],
            allergies=[a.drug_code for a in patient.allergies],
            current_medications=patient.get_current_drug_codes(),
            candidate_drugs=candidate_drugs,
            solve_time_ms=solve_time_ms,
            solutions_count=summary.get("total_candidates", 0),
            safe_count=summary.get("safe_count", 0),
            warning_count=summary.get("warning_count", 0),
            contraindicated_count=summary.get("contraindicated_count", 0),
            status="success"
        )

    except Exception as e:
        solve_time_ms = (time.time() - solve_start_time) * 1000
        import traceback
        log_error(
            error_type=type(e).__name__,
            error_message=str(e),
            context={
                "patient_id": patient.id,
                "function": "cmd_prescribe"
            },
            stack_trace=traceback.format_exc()
        )
        log_solver_run(
            patient_id=patient.id,
            patient_name=patient.name,
            diagnoses=[d.code for d in patient.diagnoses],
            allergies=[a.drug_code for a in patient.allergies],
            current_medications=patient.get_current_drug_codes(),
            candidate_drugs=candidate_drugs,
            solve_time_ms=solve_time_ms,
            solutions_count=0,
            safe_count=0,
            warning_count=0,
            contraindicated_count=0,
            status="error"
        )
        raise

    # 输出结果
    print_results(result, args.output_format)

    # 保存结果
    if args.output:
        save_results(result, args.output)


def cmd_list_drugs(args) -> None:
    """处理 list-drugs 命令"""
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(project_root, 'data')

    drug_dict_loader = load_drug_dict(data_dir)
    drugs = get_all_drugs(drug_dict_loader)

    if args.output_format == 'json':
        print(json.dumps(drugs, ensure_ascii=False, indent=2))
    else:
        print("=" * 60)
        print(f"药品字典 (共 {len(drugs)} 种)")
        print("=" * 60)
        for drug in drugs:
            print(f"{drug['code']}\t{drug['name']}\t{drug['form']}\t{drug['dose']}\t{drug['manufacturer']}")


def cmd_check_interaction(args) -> None:
    """处理 check-interaction 命令"""
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(project_root, 'data')

    drug_dict_loader = load_drug_dict(data_dir)
    interaction_loader = InteractionDictLoader()
    interaction_loader.load_from_json(os.path.join(data_dir, 'interactions_sample.json'))

    result = check_interaction(
        drug_a=args.drug_a,
        drug_b=args.drug_b,
        interaction_loader=interaction_loader,
        drug_dict_loader=drug_dict_loader
    )

    # 记录审计日志
    log_audit(
        user_id="cli",
        user_name="命令行用户",
        action="check_interaction",
        target_type="drug",
        target_id=f"{args.drug_a}+{args.drug_b}",
        details={
            "drug_a": args.drug_a,
            "drug_b": args.drug_b,
            "has_interaction": result.get("has_interaction", False),
            "interaction_type": result.get("interaction_type")
        }
    )

    if args.output_format == 'json':
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("=" * 60)
        print("药物相互作用检查")
        print("=" * 60)
        print(f"药品A: {result['drug_a']} ({result.get('drug_a_name', '')})")
        print(f"药品B: {result['drug_b']} ({result.get('drug_b_name', '')})")
        print()

        if result['has_interaction']:
            print(f"相互作用: 有 ({result['interaction_type']})")
            print(f"严重程度: {result['severity_score']}/10")
            print(f"说明: {result['description']}")
        else:
            print("相互作用: 无")
            print("说明: 这两种药物没有已知的相互作用")


def load_history_loader(data_dir: str) -> PatientHistoryLoader:
    """加载处方历史数据"""
    loader = PatientHistoryLoader()
    filepath = os.path.join(data_dir, 'history', 'prescription_history_sample.json')
    if os.path.exists(filepath):
        loader.load_from_json(filepath)
    return loader


def print_history_analysis(patient_id: str, analysis: Dict[str, Any], insights: List[str], output_format: str = 'text') -> None:
    """打印处方历史分析结果"""
    if output_format == 'json':
        print(json.dumps({
            'patient_id': patient_id,
            'analysis': analysis,
            'insights': insights
        }, ensure_ascii=False, indent=2))
        return

    print("=" * 70)
    print(f"处方历史追溯分析 — 患者 {patient_id}")
    print("=" * 70)

    # 基本信息
    print(f"\n【基本信息】")
    print(f"  总就诊次数: {analysis.get('total_visits', 0)}")
    date_range = analysis.get('date_range', ('', ''))
    print(f"  就诊日期: {date_range[0]} 至 {date_range[1]}")
    print(f"  平均用药数/次: {analysis.get('average_drugs_per_visit', 0):.1f}")
    print(f"  处方趋势: {analysis.get('prescription_trend', '数据不足')}")

    # 药品使用频次
    drug_freq = analysis.get('drug_frequency', {})
    if drug_freq:
        print(f"\n【药品使用频次】")
        sorted_drugs = sorted(drug_freq.items(), key=lambda x: x[1], reverse=True)
        for drug, count in sorted_drugs:
            print(f"  {drug}: {count}次")

    # 药品组合
    combinations = analysis.get('drug_combinations', [])
    if combinations:
        print(f"\n【处方药品组合】")
        for i, combo in enumerate(combinations, 1):
            print(f"  就诊{i}: {', '.join(combo)}")

    # 诊断分布
    diagnosis_dist = analysis.get('diagnosis_distribution', {})
    if diagnosis_dist:
        print(f"\n【诊断分布】")
        for diag, count in diagnosis_dist.items():
            print(f"  {diag}: {count}次")

    # 科室分布
    dept_dist = analysis.get('department_distribution', {})
    if dept_dist:
        print(f"\n【就诊科室分布】")
        for dept, count in dept_dist.items():
            print(f"  {dept}: {count}次")

    # 洞察
    if insights:
        print(f"\n【处方洞察】")
        for insight in insights:
            print(f"  • {insight}")


def cmd_history(args) -> None:
    """处理 history 命令"""
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(project_root, 'data')

    history_loader = load_history_loader(data_dir)

    if not history_loader.count():
        print("警告: 未找到处方历史数据")
        return

    analyzer = PrescriptionPatternAnalyzer(history_loader)

    if args.patient_id:
        # 分析指定患者
        patient_id = args.patient_id

        # 记录审计日志
        log_audit(
            user_id="cli",
            user_name="命令行用户",
            action="history_patient",
            target_type="patient",
            target_id=patient_id,
            details={"command": "history --patient-id"}
        )

        analysis = analyzer.analyze_prescription_pattern(patient_id)

        if not analysis:
            print(f"错误: 找不到患者 {patient_id} 的历史记录")
            sys.exit(1)

        generator = PatternInsightGenerator(analyzer)
        insights = generator.generate_pattern_insights(patient_id)
        print_history_analysis(patient_id, analysis, insights, args.output_format)

    elif args.list_patients:
        # 列出所有有历史记录的患者

        # 记录审计日志
        log_audit(
            user_id="cli",
            user_name="命令行用户",
            action="history_list",
            target_type="system",
            target_id="all_patients",
            details={"command": "history --list"}
        )

        if args.output_format == 'json':
            patients = [{'patient_id': h.patient_id, 'total_visits': h.get_total_visits()}
                       for h in history_loader.get_all_histories()]
            print(json.dumps({'patients': patients}, ensure_ascii=False, indent=2))
        else:
            print("=" * 60)
            print("有处方历史的患者列表")
            print("=" * 60)
            print(f"{'患者ID':<12} {'就诊次数':<10} {'日期范围':<25}")
            print("-" * 60)
            for history in history_loader.get_all_histories():
                start, end = history.get_date_range()
                print(f"{history.patient_id:<12} {history.get_total_visits():<10} {start} 至 {end}")

    elif args.summary:
        # 生成整体摘要报告

        # 记录审计日志
        log_audit(
            user_id="cli",
            user_name="命令行用户",
            action="history_summary",
            target_type="system",
            target_id="all_patients",
            details={"command": "history --summary"}
        )

        generator = PatternInsightGenerator(analyzer)
        report = generator.generate_summary_report()

        if args.output_format == 'json':
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print("=" * 60)
            print("处方历史整体摘要报告")
            print("=" * 60)
            print(f"总患者数: {report.get('total_patients', 0)}")
            print(f"总就诊次数: {report.get('total_visits', 0)}")
            print(f"平均就诊次数/患者: {report.get('average_visits_per_patient', 0)}")
            print(f"平均用药数/次: {report.get('overall_average_drugs_per_visit', 0)}")
            print(f"多重用药患者数: {report.get('patients_with_polypharmacy', 0)}")

            top_drugs = report.get('top_drugs', [])
            if top_drugs:
                print("\n常用药品 TOP5:")
                for drug_info in top_drugs:
                    print(f"  {drug_info['drug_code']}: {drug_info['count']}次")

            common_combos = report.get('common_combinations_count', 0)
            print(f"\n常见药品组合数: {common_combos}")

    elif args.find_interactions:
        # 查找潜在药物相互作用

        # 记录审计日志
        log_audit(
            user_id="cli",
            user_name="命令行用户",
            action="history_find_interactions",
            target_type="system",
            target_id="all_patients",
            details={"command": "history --find-interactions"}
        )

        interaction_loader = InteractionDictLoader()
        interaction_loader.load_from_json(os.path.join(data_dir, 'interactions_sample.json'))
        interactions_data = []
        for interaction in interaction_loader.interactions:
            interactions_data.append({
                'drug_a': interaction.drug_a,
                'drug_b': interaction.drug_b
            })

        potential = analyzer.find_potential_drug_interactions(interactions_data)

        if args.output_format == 'json':
            print(json.dumps({'potential_interactions': potential}, ensure_ascii=False, indent=2))
        else:
            if potential:
                print("=" * 60)
                print("潜在药物相互作用警告")
                print("=" * 60)
                for item in potential:
                    print(f"患者 {item['patient_id']} (就诊 {item['visit_id']}, {item['date']})")
                    print(f"  {item['drug_a']} + {item['drug_b']}")
                    print()
            else:
                print("未发现历史处方中的潜在药物相互作用")

    else:
        # 默认：显示帮助
        print("请指定操作: --patient-id, --list, --summary, 或 --find-interactions")
        sys.exit(1)

    # 保存结果
    if args.output:
        if args.output_format == 'json':
            output_data = {
                'command': 'history',
                'args': vars(args)
            }
            if args.patient_id:
                generator = PatternInsightGenerator(analyzer)
                output_data['analysis'] = analyzer.analyze_prescription_pattern(args.patient_id)
                output_data['insights'] = generator.generate_pattern_insights(args.patient_id)
            elif args.summary:
                output_data['report'] = generator.generate_summary_report()
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(output_data, ensure_ascii=False, indent=2, fp=f)
            print(f"\n结果已保存到: {args.output}")


def cmd_check_rules(args) -> None:
    """处理 check-rules 命令"""
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(project_root, 'data')

    # 加载规则引擎
    rule_engine = load_rule_engine(data_dir)

    if not rule_engine.all_rules:
        print("警告: 未找到医保规则数据")
        return

    # 创建冲突检测器
    detector = RuleConflictDetector(rule_engine)

    # 检测冲突
    print("正在检测规则冲突...")
    conflicts = detector.detect_conflicts()

    # 生成报告
    report = detector.generate_conflict_report()

    # 记录审计日志
    log_audit(
        user_id="cli",
        user_name="命令行用户",
        action="check_rules",
        target_type="rule",
        target_id="insurance_rules",
        details={
            "total_rules": len(rule_engine.all_rules),
            "conflicts_count": len(conflicts)
        }
    )

    # 输出报告
    detector.print_conflict_report(report, args.output_format)

    # 保存结果
    if args.output:
        output_data = detector.to_dict()
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(output_data, ensure_ascii=False, indent=2, fp=f)
        print(f"\n冲突报告已保存到: {args.output}")


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        description='处方路径约束求解器 — 从「禁止清单」到「安全处方区间」',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    subparsers = parser.add_subparsers(dest='command', help='子命令')

    # prescribe 命令
    prescribe_parser = subparsers.add_parser('prescribe', help='查询安全处方')
    prescribe_parser.add_argument('--patient-id', type=str, help='患者ID')
    prescribe_parser.add_argument('--diagnosis', type=str, help='诊断代码')
    prescribe_parser.add_argument('--allergies', type=str, help='过敏药品代码（逗号分隔）')
    prescribe_parser.add_argument('--current-meds', '--current_meds', type=str,
                                  dest='current_meds', help='当前用药代码（逗号分隔）')
    prescribe_parser.add_argument('--drugs', type=str, nargs='+', help='候选药品代码列表')
    prescribe_parser.add_argument('--output', '-o', type=str, help='输出文件路径')
    prescribe_parser.add_argument('--output-format', '-f', type=str, choices=['text', 'json'],
                                  default='text', help='输出格式（默认: text）')

    # list-drugs 命令
    list_parser = subparsers.add_parser('list-drugs', help='列出所有药品')
    list_parser.add_argument('--output-format', '-f', type=str, choices=['text', 'json'],
                             default='text', help='输出格式（默认: text）')

    # check-interaction 命令
    check_parser = subparsers.add_parser('check-interaction', help='检查两种药物的相互作用')
    check_parser.add_argument('--drug-a', '-a', type=str, required=True, help='药品A代码')
    check_parser.add_argument('--drug-b', '-b', type=str, required=True, help='药品B代码')
    check_parser.add_argument('--output-format', '-f', type=str, choices=['text', 'json'],
                              default='text', help='输出格式（默认: text）')

    # batch 命令
    batch_parser = subparsers.add_parser('batch', help='批量处方检测')
    batch_parser.add_argument('--input', '-i', dest='input_file', required=True,
                              help='批量请求文件（JSON 或 YAML 格式）')
    batch_parser.add_argument('--output', '-o', type=str, help='输出文件路径（.json 或 .csv）')
    batch_parser.add_argument('--output-format', '-f', type=str, choices=['text', 'json'],
                              default='text', help='输出格式（默认: text）')

    # history 命令
    history_parser = subparsers.add_parser('history', help='处方历史追溯分析')
    history_parser.add_argument('--patient-id', '-p', type=str, help='患者ID（分析指定患者）')
    history_parser.add_argument('--list', '-l', dest='list_patients', action='store_true',
                              help='列出所有有历史记录的患者')
    history_parser.add_argument('--summary', '-s', action='store_true',
                              help='生成整体摘要报告')
    history_parser.add_argument('--find-interactions', '-i', dest='find_interactions', action='store_true',
                              help='查找历史处方中的潜在药物相互作用')
    history_parser.add_argument('--output', '-o', type=str, help='输出文件路径')
    history_parser.add_argument('--output-format', '-f', type=str, choices=['text', 'json'],
                              default='text', help='输出格式（默认: text）')

    # check-rules 命令
    check_rules_parser = subparsers.add_parser('check-rules', help='检测医保规则冲突')
    check_rules_parser.add_argument('--output', '-o', type=str, help='输出文件路径')
    check_rules_parser.add_argument('--output-format', '-f', type=str, choices=['text', 'json'],
                              default='text', help='输出格式（默认: text）')

    args = parser.parse_args()

    if args.command == 'prescribe':
        cmd_prescribe(args)
    elif args.command == 'list-drugs':
        cmd_list_drugs(args)
    elif args.command == 'check-interaction':
        cmd_check_interaction(args)
    elif args.command == 'batch':
        cmd_batch(args)
    elif args.command == 'history':
        cmd_history(args)
    elif args.command == 'check-rules':
        cmd_check_rules(args)
    else:
        parser.print_help()
        print("\n示例用法:")
        print("  python -m src.cli prescribe --patient-id P001")
        print("  python -m src.cli prescribe --patient-id P002 --current-meds D007,D011")
        print("  python -m src.cli prescribe --patient-id P001 --allergies D003")
        print("  python -m src.cli list-drugs")
        print("  python -m src.cli check-interaction --drug-a D001 --drug-b D002")
        print("  python -m src.cli prescribe --patient-id P001 -o result.json -f json")
        print("  python -m src.cli batch --input batch_requests.json -o batch_results.csv -f json")
        print("  python -m src.cli batch --input batch_requests.yaml -o batch_results.json")
        print("  python -m src.cli history --patient-id P001")
        print("  python -m src.cli history --list")
        print("  python -m src.cli history --summary")
        print("  python -m src.cli history --find-interactions")
        print("  python -m src.cli check-rules")
        print("  python -m src.cli check-rules -o conflicts.json -f json")
        print("  python -m src.cli check-rules -o conflicts_report.txt -f text")


if __name__ == '__main__':
    main()