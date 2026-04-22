/**
 * 处方路径约束求解器 - Web 前端交互逻辑
 */

// API 基础地址
const API_BASE = '';

// 状态管理
const state = {
  drugs: [],
  loading: false,
  results: null,
  systemStatus: 'checking'
};

// DOM 元素
const elements = {};

// 初始化
document.addEventListener('DOMContentLoaded', async () => {
  initElements();
  initEventListeners();
  await checkSystemStatus();
  await loadDrugs();
});

function initElements() {
  elements.patientId = document.getElementById('patientId');
  elements.diagnosis = document.getElementById('diagnosis');
  elements.allergySelect = document.getElementById('allergySelect');
  elements.currentMedsSelect = document.getElementById('currentMedsSelect');
  elements.candidateDrugsSelect = document.getElementById('candidateDrugsSelect');
  elements.solveBtn = document.getElementById('solveBtn');
  elements.clearBtn = document.getElementById('clearBtn');
  elements.resultsSection = document.getElementById('resultsSection');
  elements.resultsTable = document.getElementById('resultsTable');
  elements.resultsCount = document.getElementById('resultsCount');
  elements.prescriptionOutput = document.getElementById('prescriptionOutput');
  elements.systemStatus = document.getElementById('systemStatus');
  elements.toast = document.getElementById('toast');
}

function initEventListeners() {
  elements.solveBtn.addEventListener('click', handleSolve);
  elements.clearBtn.addEventListener('click', handleClear);

  // 患者ID变化时自动加载患者信息
  elements.patientId?.addEventListener('change', handlePatientIdChange);
}

async function checkSystemStatus() {
  try {
    const response = await fetch(`${API_BASE}/api/health`);
    const data = await response.json();

    if (data.success && data.data.status === 'ok') {
      setSystemStatus('online', data.data.python_solver === 'available' ? '在线' : 'Python求解器不可用');
    } else {
      setSystemStatus('offline', '服务异常');
    }
  } catch (error) {
    setSystemStatus('offline', '服务离线');
  }
}

function setSystemStatus(status, message) {
  state.systemStatus = status;
  const badge = elements.systemStatus;
  if (badge) {
    badge.className = `status-badge ${status}`;
    badge.innerHTML = `<span class="status-dot ${status === 'online' ? 'pulse' : ''}"></span>${message}`;
  }
}

async function loadDrugs() {
  try {
    const response = await fetch(`${API_BASE}/api/drugs`);
    const data = await response.json();

    if (data.success && data.data) {
      state.drugs = data.data;
      populateDrugSelects();
    }
  } catch (error) {
    console.error('加载药品列表失败:', error);
    showToast('加载药品列表失败', 'error');
  }
}

function populateDrugSelects() {
  const allOptions = state.drugs.map(drug =>
    `<option value="${drug.code}">${drug.name} (${drug.form})</option>`
  ).join('');

  const emptyOption = '<option value="">请选择...</option>';

  // 过敏史选择
  if (elements.allergySelect) {
    elements.allergySelect.innerHTML = emptyOption + allOptions;
  }

  // 当前用药选择
  if (elements.currentMedsSelect) {
    elements.currentMedsSelect.innerHTML = emptyOption + allOptions;
  }

  // 候选药品选择
  if (elements.candidateDrugsSelect) {
    elements.candidateDrugsSelect.innerHTML = emptyOption + allOptions;
  }
}

async function handlePatientIdChange() {
  const patientId = elements.patientId?.value;
  if (!patientId) return;

  try {
    const response = await fetch(`${API_BASE}/api/patients/${patientId}`);
    const data = await response.json();

    if (data.success && data.data) {
      const patient = data.data;

      // 填充诊断
      if (patient.diagnoses && patient.diagnoses.length > 0 && elements.diagnosis) {
        elements.diagnosis.value = patient.diagnoses[0].code;
      }

      // 填充过敏史
      if (patient.allergies && elements.allergySelect) {
        const allergyCodes = patient.allergies.map(a => a.drug_code);
        Array.from(elements.allergySelect.options).forEach(option => {
          if (allergyCodes.includes(option.value)) {
            option.selected = true;
          }
        });
      }

      // 填充当前用药
      if (patient.current_medications && elements.currentMedsSelect) {
        const medCodes = patient.current_medications.map(m => m.drug_code);
        Array.from(elements.currentMedsSelect.options).forEach(option => {
          if (medCodes.includes(option.value)) {
            option.selected = true;
          }
        });
      }

      showToast('已加载患者信息', 'success');
    }
  } catch (error) {
    console.error('加载患者信息失败:', error);
  }
}

async function handleSolve() {
  if (state.loading) return;

  const request = buildRequest();

  if (!request.diagnosis && !request.patient_id) {
    showToast('请输入诊断或选择患者', 'error');
    return;
  }

  state.loading = true;
  setLoadingState(true);

  try {
    const response = await fetch(`${API_BASE}/api/prescribe`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(request)
    });

    const data = await response.json();

    if (data.success && data.data) {
      state.results = data.data;
      displayResults(data.data);
      showToast('处方求解完成', 'success');
    } else {
      showToast(data.error || '处方求解失败', 'error');
    }
  } catch (error) {
    console.error('处方求解失败:', error);
    showToast('处方求解失败: ' + error.message, 'error');
  } finally {
    state.loading = false;
    setLoadingState(false);
  }
}

function buildRequest() {
  const getSelectedValues = (select) => {
    if (!select) return [];
    return Array.from(select.selectedOptions)
      .map(option => option.value)
      .filter(v => v);
  };

  return {
    patient_id: elements.patientId?.value || undefined,
    diagnosis: elements.diagnosis?.value || undefined,
    allergies: getSelectedValues(elements.allergySelect),
    current_meds: getSelectedValues(elements.currentMedsSelect),
    candidate_drugs: getSelectedValues(elements.candidateDrugsSelect)
  };
}

function setLoadingState(loading) {
  if (loading) {
    elements.solveBtn.disabled = true;
    elements.solveBtn.innerHTML = '<span class="spinner"></span>求解中...';
  } else {
    elements.solveBtn.disabled = false;
    elements.solveBtn.innerHTML = '开始求解';
  }
}

function displayResults(result) {
  elements.resultsSection.style.display = 'block';

  // 解析安全药品列表
  const safeDrugs = result.safe_drugs || [];
  const safeDrugsDetailed = safeDrugs.map(code => {
    const drug = state.drugs.find(d => d.code === code);
    return {
      code,
      name: drug?.name || code,
      form: drug?.form || '-',
      dose: drug?.dose || '-',
      safety: getSafetyLevel(code)
    };
  });

  // 更新统计
  const totalCount = safeDrugsDetailed.length;
  const highSafety = safeDrugsDetailed.filter(d => d.safety === 'high').length;
  const mediumSafety = safeDrugsDetailed.filter(d => d.safety === 'medium').length;

  if (elements.resultsCount) {
    elements.resultsCount.textContent = `共 ${totalCount} 个安全药品`;
  }

  // 构建表格
  if (elements.resultsTable) {
    if (safeDrugsDetailed.length === 0) {
      elements.resultsTable.innerHTML = `
        <tr>
          <td colspan="5" class="empty-state">
            <div class="empty-icon">📋</div>
            <div class="empty-title">未找到安全处方</div>
            <div class="empty-desc">当前约束条件下没有符合要求的安全药品组合</div>
          </td>
        </tr>
      `;
    } else {
      elements.resultsTable.innerHTML = safeDrugsDetailed.map(drug => `
        <tr>
          <td><strong>${drug.name}</strong></td>
          <td>${drug.form}</td>
          <td>${drug.dose}</td>
          <td><span class="interaction-badge ${getSafetyBadgeClass(drug.safety)}">${getSafetyLabel(drug.safety)}</span></td>
          <td>
            <button class="copy-btn" onclick="copyDrug('${drug.code}', '${drug.name}')">复制</button>
          </td>
        </tr>
      `).join('');
    }
  }

  // 生成处方输出文本
  if (elements.prescriptionOutput) {
    const outputText = generatePrescriptionText(result, safeDrugsDetailed);
    elements.prescriptionOutput.textContent = outputText;
  }
}

function getSafetyLevel(drugCode) {
  // 基于药物相互作用和医保规则计算安全等级
  const request = buildRequest();
  const allergies = request.allergies || [];
  const currentMeds = request.current_meds || [];

  if (allergies.includes(drugCode)) return 'low';
  if (currentMeds.includes(drugCode)) return 'medium';
  return 'high';
}

function getSafetyBadgeClass(safety) {
  switch (safety) {
    case 'high': return 'safe';
    case 'medium': return 'caution';
    case 'low': return 'contraindicated';
    default: return 'safe';
  }
}

function getSafetyLabel(safety) {
  switch (safety) {
    case 'high': return '推荐';
    case 'medium': return '慎用';
    case 'low': return '注意';
    default: return '安全';
  }
}

function generatePrescriptionText(result, safeDrugs) {
  const lines = [];
  lines.push('='.repeat(50));
  lines.push('处方路径求解结果');
  lines.push('='.repeat(50));
  lines.push('');

  if (result.patient_id) {
    lines.push(`患者ID: ${result.patient_id}`);
  }
  if (result.diagnosis) {
    lines.push(`诊断: ${result.diagnosis}`);
  }
  lines.push('');

  lines.push(`安全药品数量: ${safeDrugs.length}`);
  lines.push('');
  lines.push('-' .repeat(50));
  lines.push('安全药品列表:');
  lines.push('-' .repeat(50));

  safeDrugs.forEach((drug, index) => {
    lines.push(`${index + 1}. ${drug.name} (${drug.form})`);
    lines.push(`   剂量: ${drug.dose}`);
    lines.push(`   安全等级: ${getSafetyLabel(drug.safety)}`);
    lines.push('');
  });

  if (result.compliance_notes && result.compliance_notes.length > 0) {
    lines.push('-' .repeat(50));
    lines.push('合规说明:');
    lines.push('-' .repeat(50));
    result.compliance_notes.forEach(note => {
      lines.push(`• ${note}`);
    });
  }

  if (result.warnings && result.warnings.length > 0) {
    lines.push('');
    lines.push('-' .repeat(50));
    lines.push('警告信息:');
    lines.push('-' .repeat(50));
    result.warnings.forEach(warning => {
      lines.push(`⚠ ${warning}`);
    });
  }

  lines.push('');
  lines.push('='.repeat(50));
  lines.push(`生成时间: ${new Date().toLocaleString()}`);
  lines.push('='.repeat(50));

  return lines.join('\n');
}

function copyDrug(code, name) {
  const text = `${name} (${code})`;
  navigator.clipboard.writeText(text).then(() => {
    showToast(`已复制: ${text}`, 'success');
  }).catch(() => {
    showToast('复制失败', 'error');
  });
}

function handleClear() {
  // 重置表单
  if (elements.patientId) elements.patientId.value = '';
  if (elements.diagnosis) elements.diagnosis.value = '';
  if (elements.allergySelect) Array.from(elements.allergySelect.options).forEach(o => o.selected = false);
  if (elements.currentMedsSelect) Array.from(elements.currentMedsSelect.options).forEach(o => o.selected = false);
  if (elements.candidateDrugsSelect) Array.from(elements.candidateDrugsSelect.options).forEach(o => o.selected = false);

  // 清除结果
  state.results = null;
  elements.resultsSection.style.display = 'none';
  if (elements.resultsTable) elements.resultsTable.innerHTML = '';
  if (elements.prescriptionOutput) elements.prescriptionOutput.textContent = '';

  showToast('已重置', 'success');
}

function showToast(message, type = 'info') {
  const toast = elements.toast;
  if (!toast) return;

  toast.textContent = message;
  toast.className = `toast ${type} show`;

  setTimeout(() => {
    toast.classList.remove('show');
  }, 3000);
}

// 暴露给全局的函数
window.copyDrug = copyDrug;