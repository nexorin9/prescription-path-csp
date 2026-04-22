/**
 * 处方路径求解器 API 类型定义
 */

// 诊断信息
export interface Diagnosis {
  code: string;
  name: string;
  is_chronic: boolean;
  is_contraindicated_drugs: string[];
}

// 过敏记录
export interface AllergyRecord {
  drug_code: string;
  reaction_type: string;
  severity: number;
}

// 当前用药
export interface CurrentMedication {
  drug_code: string;
  dose: string;
  frequency: string;
  start_date: string;
}

// 患者档案（API输入）
export interface PatientProfileInput {
  id: string;
  name: string;
  diagnoses: Diagnosis[];
  allergies: AllergyRecord[];
  current_medications: CurrentMedication[];
}

// 药品信息
export interface Drug {
  code: string;
  name: string;
  form: string;
  dose: string;
  manufacturer?: string;
}

// 处方结果项
export interface PrescriptionItem {
  drug_code: string;
  name?: string;
  form?: string;
  dose?: string;
  manufacturer?: string;
  status: 'safe' | 'warning' | 'contraindicated';
  interaction_warnings: string[];
  contraindicated_drugs: string[];
}

// 处方结果摘要
export interface PrescriptionSummary {
  total_candidates: number;
  safe_count: number;
  warning_count: number;
  contraindicated_count: number;
}

// 处方结果
export interface PrescriptionResult {
  summary: PrescriptionSummary;
  safe_prescriptions: PrescriptionItem[];
  warning_prescriptions: PrescriptionItem[];
  contraindicated_prescriptions: PrescriptionItem[];
}

// 药物相互作用
export interface DrugInteraction {
  drug_a: string;
  drug_b: string;
  drug_a_name?: string;
  drug_b_name?: string;
  has_interaction: boolean;
  interaction_type?: string;
  description?: string;
  severity_score?: number;
}

// API响应基础格式
export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
}

// 处方请求
export interface PrescribeRequest {
  patient_id?: string;
  patient?: PatientProfileInput;
  diagnosis?: string;
  allergies?: string[];
  current_meds?: string[];
  candidate_drugs?: string[];
}

// 健康检查响应
export interface HealthCheckResponse {
  status: 'ok' | 'error';
  timestamp: string;
  version: string;
  python_solver: 'available' | 'unavailable';
}