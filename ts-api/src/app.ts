/**
 * 处方路径约束求解器 Web API 服务
 * Express.js + TypeScript
 */

import express, { Request, Response, NextFunction } from 'express';
import cors from 'cors';
import helmet from 'helmet';
import bodyParser from 'body-parser';
import * as path from 'path';
import * as fs from 'fs';

import {
  ApiResponse,
  PrescriptionResult,
  Drug,
  DrugInteraction,
  PrescribeRequest,
  HealthCheckResponse
} from './types';
import {
  loadDrugs,
  loadPatient,
  runPrescriptionSolver,
  checkDrugInteraction,
  checkPythonSolver
} from './python_ipc';
import {
  authMiddleware,
  optionalAuthMiddleware,
  generateApiKey,
  listApiKeys,
  revokeApiKey
} from './middleware/auth';
import {
  combinedRateLimit,
  getRateLimitStatus,
  perMinuteRateLimit
} from './middleware/rate_limit';

// 创建 Express 应用
const app = express();
const PORT = process.env.PORT || 3000;
const VERSION = '1.0.0';

// 中间件配置
app.use(helmet());
app.use(cors());
app.use(bodyParser.json({ limit: '10mb' }));
app.use(bodyParser.urlencoded({ extended: true }));

// 请求日志中间件
app.use((req: Request, _res: Response, next: NextFunction) => {
  console.log(`[${new Date().toISOString()}] ${req.method} ${req.path}`);
  next();
});

// 静态文件目录（用于前端页面）
const publicPath = path.join(__dirname, '..', 'public');
if (fs.existsSync(publicPath)) {
  app.use(express.static(publicPath));
}

// ==================== API 路由 ====================

// 健康检查（无需认证）
app.get('/api/health', async (_req: Request, res: Response) => {
  const pythonAvailable = await checkPythonSolver();

  const response: HealthCheckResponse = {
    status: 'ok',
    timestamp: new Date().toISOString(),
    version: VERSION,
    python_solver: pythonAvailable ? 'available' : 'unavailable'
  };

  res.json(response);
});

// API Key 管理 - 生成新 Key（无需认证，用于初始获取 Key）
app.post('/api/key/generate', async (req: Request, res: Response) => {
  try {
    const { name, rate_limit_per_minute, rate_limit_per_hour } = req.body as {
      name?: string;
      rate_limit_per_minute?: number;
      rate_limit_per_hour?: number;
    };

    if (!name) {
      const response: ApiResponse<null> = {
        success: false,
        error: '请提供 Key 名称（name）'
      };
      res.status(400).json(response);
      return;
    }

    const result = generateApiKey(
      name,
      rate_limit_per_minute,
      rate_limit_per_hour
    );

    const response: ApiResponse<typeof result> = {
      success: true,
      data: result,
      message: '请妥善保存您的 API Key，只显示一次'
    };

    res.status(201).json(response);
  } catch (error) {
    const response: ApiResponse<null> = {
      success: false,
      error: error instanceof Error ? error.message : '生成 API Key 失败'
    };
    res.status(500).json(response);
  }
});

// API Key 管理 - 列出所有 Key 信息（需要认证）
app.get('/api/keys', authMiddleware, async (_req: Request, res: Response) => {
  try {
    const keys = listApiKeys();
    const response: ApiResponse<typeof keys> = {
      success: true,
      data: keys
    };
    res.json(response);
  } catch (error) {
    const response: ApiResponse<null> = {
      success: false,
      error: error instanceof Error ? error.message : '获取 API Key 列表失败'
    };
    res.status(500).json(response);
  }
});

// API Key 管理 - 吊销 Key（需要认证）
app.delete('/api/key/:key', authMiddleware, async (req: Request, res: Response) => {
  try {
    const { key } = req.params;

    const success = revokeApiKey(key);

    if (success) {
      const response: ApiResponse<{ revoked: boolean }> = {
        success: true,
        data: { revoked: true }
      };
      res.json(response);
    } else {
      const response: ApiResponse<null> = {
        success: false,
        error: 'API Key 不存在'
      };
      res.status(404).json(response);
    }
  } catch (error) {
    const response: ApiResponse<null> = {
      success: false,
      error: error instanceof Error ? error.message : '吊销 API Key 失败'
    };
    res.status(500).json(response);
  }
});

// 限流状态查询（需要认证）
app.get('/api/rate-limit-status', authMiddleware, (req: Request, res: Response) => {
  const status = getRateLimitStatus(req);
  const response: ApiResponse<typeof status> = {
    success: true,
    data: status
  };
  res.json(response);
});

// 获取药品列表（可选认证，受速率限制）
app.get('/api/drugs', optionalAuthMiddleware, perMinuteRateLimit(120), async (req: Request, res: Response) => {
  try {
    const drugs = await loadDrugs();

    const response: ApiResponse<Drug[]> = {
      success: true,
      data: drugs
    };

    res.json(response);
  } catch (error) {
    const response: ApiResponse<null> = {
      success: false,
      error: error instanceof Error ? error.message : '加载药品数据失败'
    };
    res.status(500).json(response);
  }
});

// 查询药物相互作用（可选认证，受速率限制）
// GET /api/interactions?drug=D001&drug=D002
app.get('/api/interactions', optionalAuthMiddleware, perMinuteRateLimit(120), async (req: Request, res: Response) => {
  try {
    const drugs = req.query.drug as string[] | string | undefined;

    if (!drugs) {
      const response: ApiResponse<null> = {
        success: false,
        error: '请提供至少一个药品代码'
      };
      res.status(400).json(response);
      return;
    }

    const drugArray = Array.isArray(drugs) ? drugs : [drugs];

    if (drugArray.length === 1) {
      // 查询单个药品的所有相互作用
      const interactions = await loadDrugInteractions(drugArray[0]);
      const response: ApiResponse<DrugInteraction[]> = {
        success: true,
        data: interactions
      };
      res.json(response);
    } else if (drugArray.length === 2) {
      // 查询两种药物的相互作用
      const result = await checkDrugInteraction(drugArray[0], drugArray[1]);
      const response: ApiResponse<DrugInteraction> = {
        success: true,
        data: result
      };
      res.json(response);
    } else {
      const response: ApiResponse<null> = {
        success: false,
        error: '最多支持查询两个药品的相互作用'
      };
      res.status(400).json(response);
    }
  } catch (error) {
    const response: ApiResponse<null> = {
      success: false,
      error: error instanceof Error ? error.message : '查询药物相互作用失败'
    };
    res.status(500).json(response);
  }
});

// 获取单个患者信息（需要认证，受速率限制）
app.get('/api/patients/:patientId', authMiddleware, perMinuteRateLimit(120), async (req: Request, res: Response) => {
  try {
    const { patientId } = req.params;
    const patient = await loadPatient(patientId);

    if (!patient) {
      const response: ApiResponse<null> = {
        success: false,
        error: `找不到患者 ${patientId}`
      };
      res.status(404).json(response);
      return;
    }

    const response: ApiResponse<any> = {
      success: true,
      data: patient
    };
    res.json(response);
  } catch (error) {
    const response: ApiResponse<null> = {
      success: false,
      error: error instanceof Error ? error.message : '获取患者信息失败'
    };
    res.status(500).json(response);
  }
});

// 处方路径求解（需要认证，受速率限制）
app.post('/api/prescribe', authMiddleware, combinedRateLimit(), async (req: Request, res: Response) => {
  try {
    const {
      patient_id,
      patient,
      diagnosis,
      allergies,
      current_meds,
      candidate_drugs
    } = req.body as PrescribeRequest;

    // 如果提供了患者ID，先加载患者信息
    let finalPatient = patient;
    let finalPatientId = patient_id;
    let finalAllergies = allergies || [];
    let finalCurrentMeds = current_meds || [];
    let finalDiagnosis = diagnosis;

    if (patient_id && !patient) {
      const loadedPatient = await loadPatient(patient_id);
      if (loadedPatient) {
        finalPatient = loadedPatient;
        finalPatientId = loadedPatient.id;
        finalDiagnosis = finalDiagnosis || loadedPatient.diagnoses?.[0]?.code;
        finalAllergies = allergies || loadedPatient.allergies?.map((a: any) => a.drug_code) || [];
        finalCurrentMeds = current_meds || loadedPatient.current_medications?.map((m: any) => m.drug_code) || [];
      }
    }

    // 如果既没有患者ID也没有患者对象，创建一个匿名患者
    if (!finalPatient && !patient_id) {
      finalPatient = {
        id: 'anonymous',
        name: '匿名用户',
        diagnoses: diagnosis ? [{ code: diagnosis, name: diagnosis, is_chronic: false, is_contraindicated_drugs: [] }] : [],
        allergies: [],
        current_medications: []
      };
      finalPatientId = 'anonymous';
    }

    // 如果有患者对象但没有ID
    if (finalPatient && !finalPatientId) {
      finalPatientId = finalPatient.id;
    }

    // 运行求解器
    const result = await runPrescriptionSolver(
      finalPatientId,
      finalPatient,
      finalDiagnosis,
      finalAllergies,
      finalCurrentMeds,
      candidate_drugs
    );

    const response: ApiResponse<PrescriptionResult> = {
      success: true,
      data: result
    };
    res.json(response);
  } catch (error) {
    const response: ApiResponse<null> = {
      success: false,
      error: error instanceof Error ? error.message : '处方求解失败'
    };
    res.status(500).json(response);
  }
});

// 批量处方检测（需要认证，受速率限制）
app.post('/api/prescribe/batch', authMiddleware, combinedRateLimit(), async (req: Request, res: Response) => {
  try {
    const { requests } = req.body as { requests: PrescribeRequest[] };

    if (!Array.isArray(requests) || requests.length === 0) {
      const response: ApiResponse<null> = {
        success: false,
        error: '请提供有效的请求数组'
      };
      res.status(400).json(response);
      return;
    }

    const results: PrescriptionResult[] = [];

    for (const request of requests) {
      const {
        patient_id,
        patient,
        diagnosis,
        allergies,
        current_meds,
        candidate_drugs
      } = request;

      let finalPatient = patient;
      let finalPatientId = patient_id || patient?.id || 'anonymous';

      if (patient_id && !patient) {
        const loadedPatient = await loadPatient(patient_id);
        if (loadedPatient) {
          finalPatient = loadedPatient;
        }
      }

      const result = await runPrescriptionSolver(
        finalPatientId,
        finalPatient,
        diagnosis,
        allergies,
        current_meds,
        candidate_drugs
      );

      results.push(result);
    }

    const response: ApiResponse<PrescriptionResult[]> = {
      success: true,
      data: results
    };
    res.json(response);
  } catch (error) {
    const response: ApiResponse<null> = {
      success: false,
      error: error instanceof Error ? error.message : '批量处方检测失败'
    };
    res.status(500).json(response);
  }
});

// ==================== 错误处理 ====================

// 404 处理
app.use((_req: Request, res: Response) => {
  const response: ApiResponse<null> = {
    success: false,
    error: 'API 路由不存在'
  };
  res.status(404).json(response);
});

// 全局错误处理中间件
app.use((err: Error, _req: Request, res: Response, _next: NextFunction) => {
  console.error('Unhandled error:', err);

  const response: ApiResponse<null> = {
    success: false,
    error: err.message || '服务器内部错误'
  };
  res.status(500).json(response);
});

// ==================== 辅助函数 ====================

// 加载单个药品的所有相互作用
async function loadDrugInteractions(drugCode: string): Promise<DrugInteraction[]> {
  const interactions = await loadInteractionsAll();
  const drugs = await loadDrugs();
  const results: DrugInteraction[] = [];

  for (const interaction of interactions) {
    if (interaction.drug_a === drugCode || interaction.drug_b === drugCode) {
      const otherDrug = interaction.drug_a === drugCode ? interaction.drug_b : interaction.drug_a;
      const drugInfo = drugs.find((d) => d.code === otherDrug);

      results.push({
        drug_a: drugCode,
        drug_b: otherDrug,
        drug_a_name: drugs.find((d) => d.code === drugCode)?.name || drugCode,
        drug_b_name: drugInfo?.name || otherDrug,
        has_interaction: true,
        interaction_type: interaction.type,
        description: interaction.description,
        severity_score: interaction.severity_score
      });
    }
  }

  return results;
}

// 加载所有相互作用数据
async function loadInteractionsAll(): Promise<any[]> {
  return new Promise((resolve, reject) => {
    const projectRoot = path.join(__dirname, '..', '..');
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

// ==================== 启动服务器 ====================

app.listen(PORT, () => {
  console.log(`========================================`);
  console.log(`处方路径约束求解器 API 服务`);
  console.log(`版本: ${VERSION}`);
  console.log(`========================================`);
  console.log(`服务地址: http://localhost:${PORT}`);
  console.log(`API 端点:`);
  console.log(`  GET  /api/health             - 健康检查（无需认证）`);
  console.log(`  POST /api/key/generate        - 生成 API Key（无需认证）`);
  console.log(`  GET  /api/keys               - 列出 Key 信息（需认证）`);
  console.log(`  DELETE /api/key/:key         - 吊销 API Key（需认证）`);
  console.log(`  GET  /api/rate-limit-status  - 查询限流状态（需认证）`);
  console.log(`  GET  /api/drugs              - 获取药品列表（可选认证）`);
  console.log(`  GET  /api/interactions       - 查询药物相互作用（可选认证）`);
  console.log(`  GET  /api/patients/:id       - 获取患者信息（需认证）`);
  console.log(`  POST /api/prescribe         - 处方路径求解（需认证）`);
  console.log(`  POST /api/prescribe/batch   - 批量处方检测（需认证）`);
  console.log(`========================================`);
  console.log(`认证方式: Authorization: Bearer <API_KEY>`);
  console.log(`默认限流: 60次/分钟, 1000次/小时`);
  console.log(`========================================`);
});

export default app;