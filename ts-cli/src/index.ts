/**
 * 处方路径约束求解器 — TypeScript CLI 入口
 * prescription-path-csp TypeScript/Node.js CLI
 */

import { Command } from 'commander';
import chalk from 'chalk';
import { prescribe } from './prescribe';
import { listDrugs } from './list-drugs';
import { checkInteraction } from './check-interaction';

const program = new Command();

program
  .name('prescribe')
  .description('处方路径约束求解器 CLI — 从「禁止清单」到「安全处方区间」')
  .version('1.0.0');

// prescribe 命令
program
  .command('prescribe')
  .description('查询安全处方路径')
  .option('--patient-id <id>', '患者ID')
  .option('--diagnosis <code>', '诊断代码')
  .option('--allergies <codes>', '过敏药品代码（逗号分隔）')
  .option('--current-meds <codes>', '当前用药代码（逗号分隔）')
  .option('--drugs <codes...>', '候选药品代码列表')
  .option('--output <path>', '输出文件路径')
  .option('--output-format <format>', '输出格式 (text|json)', 'text')
  .action(async (options) => {
    try {
      await prescribe(options);
    } catch (error) {
      console.error(chalk.red('错误:'), error instanceof Error ? error.message : String(error));
      process.exit(1);
    }
  });

// list-drugs 命令
program
  .command('list-drugs')
  .description('列出所有可用药品')
  .option('--output-format <format>', '输出格式 (text|json)', 'text')
  .action(async (options) => {
    try {
      await listDrugs(options);
    } catch (error) {
      console.error(chalk.red('错误:'), error instanceof Error ? error.message : String(error));
      process.exit(1);
    }
  });

// check-interaction 命令
program
  .command('check-interaction')
  .description('检查两种药物的相互作用')
  .requiredOption('--drug-a <code>', '药品A代码')
  .requiredOption('--drug-b <code>', '药品B代码')
  .option('--output-format <format>', '输出格式 (text|json)', 'text')
  .action(async (options) => {
    try {
      await checkInteraction(options);
    } catch (error) {
      console.error(chalk.red('错误:'), error instanceof Error ? error.message : String(error));
      process.exit(1);
    }
  });

program.parse();
