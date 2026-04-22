/**
 * Python 求解器进程间通信模块
 */

import { spawn, ChildProcess } from 'child_process';
import * as path from 'path';
import * as fs from 'fs';
import { PrescriptionResult, Drug, DrugInteraction, PatientProfileInput } from './types';

// 获取项目根目录
function getProjectRoot(): string {
  // ts-api/src/python_ipc.ts -> prescription-path-csp/
  const currentDir = __dirname;
  // dist/src/python_ipc.js -> dist -> ts-api -> prescription-path-csp
  const projectRoot = path.join(currentDir, '..', '..');
  return projectRoot;
}

// 加载药品字典
export async function loadDrugs(): Promise<Drug[]> {
  return new Promise((resolve, reject) => {
    const projectRoot = getProjectRoot();
    const dataFile = path.join(projectRoot, 'data', 'drugs_sample.json');

    try {
      if (fs.existsSync(dataFile)) {
        const data = JSON.parse(fs.readFileSync(dataFile, 'utf-8'));
        resolve(data.drugs || []);
      } else {
        resolve([]);
      }
    } catch (error) {
      reject(error);
    }
  });
}

// 加载相互作用数据
export async function loadInteractions(): Promise<any[]> {
  return new Promise((resolve, reject) => {
    const projectRoot = getProjectRoot();
    const dataFile = path.join(projectRoot, 'data', 'interactions_sample.json');

    try {
      if (fs.existsSync(dataFile)) {
        const data = JSON.parse(fs.readFileSync(dataFile, 'utf-8'));
        resolve(data.interactions || []);
      } else {
        resolve([]);
      }
    } catch (error) {
      reject(error);
    }
  });
}

// 加载患者信息
export async function loadPatient(patientId: string): Promise<PatientProfileInput | null> {
  return new Promise((resolve, reject) => {
    const projectRoot = getProjectRoot();
    const dataFile = path.join(projectRoot, 'data', 'patients_sample.json');

    try {
      if (fs.existsSync(dataFile)) {
        const data = JSON.parse(fs.readFileSync(dataFile, 'utf-8'));
        const patient = data.patients?.find((p: any) => p.id === patientId);
        resolve(patient || null);
      } else {
        resolve(null);
      }
    } catch (error) {
      reject(error);
    }
  });
}

// 运行 Python CLI 获取处方结果
export async function runPrescriptionSolver(
  patientId?: string,
  patient?: PatientProfileInput,
  diagnosis?: string,
  allergies?: string[],
  currentMeds?: string[],
  candidateDrugs?: string[]
): Promise<PrescriptionResult> {
  return new Promise((resolve, reject) => {
    const projectRoot = getProjectRoot();
    const cliPath = path.join(projectRoot, 'src', 'cli.py');

    // 构建参数
    const args: string[] = ['prescribe'];

    if (patientId) {
      args.push('--patient-id', patientId);
    }

    if (diagnosis) {
      args.push('--diagnosis', diagnosis);
    }

    if (allergies && allergies.length > 0) {
      args.push('--allergies', allergies.join(','));
    }

    if (currentMeds && currentMeds.length > 0) {
      args.push('--current-meds', currentMeds.join(','));
    }

    if (candidateDrugs && candidateDrugs.length > 0) {
      args.push('--drugs', ...candidateDrugs);
    }

    // 使用 JSON 输出
    args.push('--output-format', 'json');

    const pythonProcess = spawn('python', [cliPath, ...args], {
      cwd: projectRoot,
      stdio: ['pipe', 'pipe', 'pipe'],
      shell: true
    });

    let stdout = '';
    let stderr = '';

    pythonProcess.stdout?.on('data', (data) => {
      stdout += data.toString();
    });

    pythonProcess.stderr?.on('data', (data) => {
      stderr += data.toString();
    });

    pythonProcess.on('close', (code) => {
      if (code === 0) {
        try {
          // 尝试解析 JSON 输出
          const lines = stdout.split('\n');
          let jsonOutput = '';
          let inJson = false;

          for (const line of lines) {
            if (line.trim().startsWith('{') || inJson) {
              inJson = true;
              jsonOutput += line;
            }
          }

          if (jsonOutput) {
            const result = JSON.parse(jsonOutput);
            resolve(result);
          } else {
            // 如果没有 JSON 输出，构造默认结果
            resolve({
              summary: {
                total_candidates: 0,
                safe_count: 0,
                warning_count: 0,
                contraindicated_count: 0
              },
              safe_prescriptions: [],
              warning_prescriptions: [],
              contraindicated_prescriptions: []
            });
          }
        } catch (parseError) {
          // 解析失败，构造默认结果
          resolve({
            summary: {
              total_candidates: 0,
              safe_count: 0,
              warning_count: 0,
              contraindicated_count: 0
            },
            safe_prescriptions: [],
            warning_prescriptions: [],
            contraindicated_prescriptions: []
          });
        }
      } else {
        // Python 进程失败，返回默认结果
        console.error('Python solver error:', stderr);
        resolve({
          summary: {
            total_candidates: 0,
            safe_count: 0,
            warning_count: 0,
            contraindicated_count: 0
          },
          safe_prescriptions: [],
          warning_prescriptions: [],
          contraindicated_prescriptions: []
        });
      }
    });

    pythonProcess.on('error', (error) => {
      console.error('Failed to start Python process:', error);
      // 即使出错也返回默认结果，而不是拒绝
      resolve({
        summary: {
          total_candidates: 0,
          safe_count: 0,
          warning_count: 0,
          contraindicated_count: 0
        },
        safe_prescriptions: [],
        warning_prescriptions: [],
        contraindicated_prescriptions: []
      });
    });
  });
}

// 检查两种药物的相互作用
export async function checkDrugInteraction(drugA: string, drugB: string): Promise<DrugInteraction> {
  return new Promise((resolve) => {
    const result: DrugInteraction = {
      drug_a: drugA,
      drug_b: drugB,
      has_interaction: false
    };

    loadDrugs().then((drugs) => {
      const drug1 = drugs.find((d) => d.code === drugA);
      const drug2 = drugs.find((d) => d.code === drugB);

      result.drug_a_name = drug1?.name || drugA;
      result.drug_b_name = drug2?.name || drugB;

      loadInteractions().then((interactions) => {
        for (const interaction of interactions) {
          if (
            (interaction.drug_a === drugA && interaction.drug_b === drugB) ||
            (interaction.drug_a === drugB && interaction.drug_b === drugA)
          ) {
            result.has_interaction = true;
            result.interaction_type = interaction.type;
            result.description = interaction.description;
            result.severity_score = interaction.severity_score;
            break;
          }
        }
        resolve(result);
      });
    });
  });
}

// 检查 Python 求解器是否可用
export async function checkPythonSolver(): Promise<boolean> {
  return new Promise((resolve) => {
    const projectRoot = getProjectRoot();
    const cliPath = path.join(projectRoot, 'src', 'cli.py');

    const pythonProcess = spawn('python', ['-c', 'import ortools; print("ok")'], {
      cwd: projectRoot,
      stdio: ['pipe', 'pipe', 'pipe'],
      shell: true,
      timeout: 5000
    });

    pythonProcess.on('close', (code) => {
      resolve(code === 0);
    });

    pythonProcess.on('error', () => {
      resolve(false);
    });

    // 5秒超时
    setTimeout(() => {
      pythonProcess.kill();
      resolve(false);
    }, 5000);
  });
}