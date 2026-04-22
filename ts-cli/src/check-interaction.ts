/**
 * 药物相互作用检查命令实现
 * check-interaction command implementation
 */

import { spawn } from 'child_process';
import chalk from 'chalk';
import * as path from 'path';

interface CheckInteractionOptions {
  drugA: string;
  drugB: string;
  outputFormat?: string;
}

function findPythonPath(): string {
  const possiblePython = ['python', 'python3', 'py'];
  for (const py of possiblePython) {
    try {
      const { execSync } = require('child_process');
      execSync(`${py} --version`, { encoding: 'utf-8', stdio: ['pipe', 'pipe', 'pipe'] });
      return py;
    } catch {
      continue;
    }
  }
  return 'python';
}

function runPythonCli(args: string[]): Promise<string> {
  return new Promise((resolve, reject) => {
    const projectRoot = path.resolve(__dirname, '..', '..');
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

export async function checkInteraction(options: CheckInteractionOptions): Promise<void> {
  const args: string[] = [
    'check-interaction',
    '--drug-a', options.drugA,
    '--drug-b', options.drugB
  ];

  if (options.outputFormat) {
    args.push('--output-format', options.outputFormat);
  }

  console.log(chalk.blue.bold('\n药物相互作用检查\n'));
  console.log(chalk.gray('─'.repeat(60)));

  try {
    const result = await runPythonCli(args);

    if (options.outputFormat === 'json') {
      const data = JSON.parse(result);
      console.log(JSON.stringify(data, null, 2));
    } else {
      const lines = result.split('\n');
      for (const line of lines) {
        if (line.includes('=')) {
          console.log(chalk.cyan.bold(line));
        } else if (line.includes('药品A:') || line.includes('药品B:')) {
          console.log(chalk.white(line));
        } else if (line.includes('相互作用: 有')) {
          console.log(chalk.red.bold(line));
        } else if (line.includes('相互作用: 无')) {
          console.log(chalk.green.bold(line));
        } else if (line.includes('严重程度:')) {
          const severity = parseInt(line.match(/(\d+)/)?.[1] || '0');
          if (severity >= 7) {
            console.log(chalk.red(line));
          } else if (severity >= 4) {
            console.log(chalk.yellow(line));
          } else {
            console.log(chalk.green(line));
          }
        } else if (line.includes('说明:')) {
          console.log(chalk.gray(line));
        } else if (line.trim()) {
          console.log(line);
        }
      }
    }
  } catch (error) {
    console.error(chalk.red('相互作用检查失败:'), error instanceof Error ? error.message : String(error));
    throw error;
  }
}
