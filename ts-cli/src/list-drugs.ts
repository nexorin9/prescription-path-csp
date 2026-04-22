/**
 * 药品列表命令实现
 * list-drugs command implementation
 */

import { spawn } from 'child_process';
import chalk from 'chalk';
import * as path from 'path';

interface ListDrugsOptions {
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

export async function listDrugs(options: ListDrugsOptions): Promise<void> {
  const args: string[] = ['list-drugs'];

  if (options.outputFormat) {
    args.push('--output-format', options.outputFormat);
  }

  console.log(chalk.blue.bold('\n药品字典查询\n'));
  console.log(chalk.gray('─'.repeat(60)));

  try {
    const result = await runPythonCli(args);

    if (options.outputFormat === 'json') {
      const data = JSON.parse(result);
      console.log(JSON.stringify(data, null, 2));
      console.log(chalk.gray(`\n共 ${data.length} 种药品`));
    } else {
      const lines = result.split('\n');
      for (const line of lines) {
        if (line.includes('=')) {
          console.log(chalk.cyan.bold(line));
        } else if (line.includes('\t')) {
          const parts = line.split('\t');
          const [code, name, form, dose, manufacturer] = parts;
          console.log(
            chalk.white(`${code}`) + chalk.gray('\t') +
            chalk.green(`${name}`) + chalk.gray('\t') +
            chalk.blue(`${form}`) + chalk.gray('\t') +
            chalk.yellow(`${dose}`) + chalk.gray('\t') +
            chalk.white(`${manufacturer}`)
          );
        } else if (line.trim()) {
          console.log(line);
        }
      }
    }
  } catch (error) {
    console.error(chalk.red('获取药品列表失败:'), error instanceof Error ? error.message : String(error));
    throw error;
  }
}
