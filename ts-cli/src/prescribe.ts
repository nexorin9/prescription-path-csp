/**
 * 处方路径推荐命令实现
 * prescribe command implementation
 */

import { spawn } from 'child_process';
import chalk from 'chalk';
import * as path from 'path';

interface PrescribeOptions {
  patientId?: string;
  diagnosis?: string;
  allergies?: string;
  currentMeds?: string;
  drugs?: string[];
  output?: string;
  outputFormat?: string;
}

function findPythonPath(): string {
  // 尝试多种方式找到 Python
  const possiblePython = ['python', 'python3', 'py'];

  for (const py of possiblePython) {
    try {
      const { execSync } = require('child_process');
      execSync(`${py} --version`, { encoding: 'utf-8', stdio: ['pipe', 'pipe', 'pipe'] });
      return py;
    } catch {
      // 继续尝试下一个
    }
  }

  // 默认返回 python，让系统 PATH 来决定
  return 'python';
}

function runPythonCli(args: string[]): Promise<string> {
  return new Promise((resolve, reject) => {
    // 找到项目根目录 (ts-cli 的父目录)
    const projectRoot = path.resolve(__dirname, '..', '..');

    // 构建 Python 命令参数
    const pythonArgs = ['-m', 'src.cli', ...args];

    console.log(chalk.gray(`执行: python ${pythonArgs.join(' ')}`));

    const python = spawn(findPythonPath(), pythonArgs, {
      cwd: projectRoot,
      shell: true,
      stdio: ['pipe', 'pipe', 'pipe']
    });

    let stdout = '';
    let stderr = '';

    python.stdout?.on('data', (data: Buffer) => {
      stdout += data.toString();
    });

    python.stderr?.on('data', (data: Buffer) => {
      stderr += data.toString();
    });

    python.on('close', (code: number | null) => {
      if (code === 0) {
        resolve(stdout);
      } else {
        reject(new Error(stderr || `Python 进程退出码: ${code}`));
      }
    });

    python.on('error', (err: Error) => {
      reject(err);
    });
  });
}

export async function prescribe(options: PrescribeOptions): Promise<void> {
  const args: string[] = ['prescribe'];

  if (options.patientId) {
    args.push('--patient-id', options.patientId);
  }

  if (options.diagnosis) {
    args.push('--diagnosis', options.diagnosis);
  }

  if (options.allergies) {
    args.push('--allergies', options.allergies);
  }

  if (options.currentMeds) {
    args.push('--current-meds', options.currentMeds);
  }

  if (options.drugs && options.drugs.length > 0) {
    args.push('--drugs', ...options.drugs);
  }

  if (options.output) {
    args.push('--output', options.output);
  }

  if (options.outputFormat) {
    args.push('--output-format', options.outputFormat);
  }

  console.log(chalk.blue.bold('\n处方路径分析\n'));
  console.log(chalk.gray('─'.repeat(60)));

  try {
    const result = await runPythonCli(args);

    if (options.outputFormat === 'json') {
      console.log(result);
    } else {
      // 彩色输出处理
      const lines = result.split('\n');
      for (const line of lines) {
        if (line.includes('【安全药品】')) {
          console.log(chalk.green.bold('\n' + line));
        } else if (line.includes('【警告药品】')) {
          console.log(chalk.yellow.bold('\n' + line));
        } else if (line.includes('【禁忌药品】')) {
          console.log(chalk.red.bold('\n' + line));
        } else if (line.startsWith('  •')) {
          console.log(chalk.green(line));
        } else if (line.startsWith('  ⚠')) {
          console.log(chalk.yellow(line));
        } else if (line.startsWith('  ✗')) {
          console.log(chalk.red(line));
        } else if (line.includes('=')) {
          // 分隔线
        } else {
          console.log(line);
        }
      }
    }

    if (options.output) {
      console.log(chalk.blue(`\n结果已保存到: ${options.output}`));
    }
  } catch (error) {
    console.error(chalk.red('处方分析失败:'), error instanceof Error ? error.message : String(error));
    throw error;
  }
}
