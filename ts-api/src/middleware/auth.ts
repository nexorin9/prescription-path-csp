/**
 * API 认证中间件
 * 基于 API Key 的简单认证机制
 */

import { Request, Response, NextFunction } from 'express';
import * as fs from 'fs';
import * as path from 'path';
import * as crypto from 'crypto';

// API Key 存储结构
interface ApiKeyStore {
  keys: {
    [key: string]: {
      key: string;
      name: string;
      created_at: string;
      last_used: string | null;
      is_active: boolean;
      rate_limit_per_minute: number;
      rate_limit_per_hour: number;
    }
  }
}

// API Key 存储文件路径
const STORE_FILE = path.join(__dirname, '..', '..', 'data', 'api_keys.json');

// 默认配置
const DEFAULT_RATE_LIMIT_PER_MINUTE = 60;
const DEFAULT_RATE_LIMIT_PER_HOUR = 1000;

// 加载 API Key 存储
function loadKeyStore(): ApiKeyStore {
  try {
    if (fs.existsSync(STORE_FILE)) {
      const data = fs.readFileSync(STORE_FILE, 'utf-8');
      return JSON.parse(data);
    }
  } catch (error) {
    console.error('Failed to load API key store:', error);
  }
  return { keys: {} };
}

// 保存 API Key 存储
function saveKeyStore(store: ApiKeyStore): void {
  try {
    const dir = path.dirname(STORE_FILE);
    if (!fs.existsSync(dir)) {
      fs.mkdirSync(dir, { recursive: true });
    }
    fs.writeFileSync(STORE_FILE, JSON.stringify(store, null, 2));
  } catch (error) {
    console.error('Failed to save API key store:', error);
  }
}

// 生成新的 API Key
export function generateApiKey(name: string, rateLimitPerMinute: number = DEFAULT_RATE_LIMIT_PER_MINUTE, rateLimitPerHour: number = DEFAULT_RATE_LIMIT_PER_HOUR): { key: string; name: string; created_at: string } {
  const key = `ppx_${crypto.randomBytes(24).toString('hex')}`;
  const store = loadKeyStore();

  store.keys[key] = {
    key,
    name,
    created_at: new Date().toISOString(),
    last_used: null,
    is_active: true,
    rate_limit_per_minute: rateLimitPerMinute,
    rate_limit_per_hour: rateLimitPerHour
  };

  saveKeyStore(store);

  return { key, name, created_at: store.keys[key].created_at };
}

// 验证 API Key
export function validateApiKey(key: string): { valid: boolean; name?: string; rate_limit_per_minute?: number; rate_limit_per_hour?: number } {
  const store = loadKeyStore();
  const keyInfo = store.keys[key];

  if (!keyInfo || !keyInfo.is_active) {
    return { valid: false };
  }

  // 更新最后使用时间
  keyInfo.last_used = new Date().toISOString();
  saveKeyStore(store);

  return {
    valid: true,
    name: keyInfo.name,
    rate_limit_per_minute: keyInfo.rate_limit_per_minute,
    rate_limit_per_hour: keyInfo.rate_limit_per_hour
  };
}

// 吊销 API Key
export function revokeApiKey(key: string): boolean {
  const store = loadKeyStore();

  if (!store.keys[key]) {
    return false;
  }

  store.keys[key].is_active = false;
  saveKeyStore(store);
  return true;
}

// 获取所有 API Key 信息（不包含密钥本身）
export function listApiKeys(): { name: string; created_at: string; last_used: string | null; is_active: boolean }[] {
  const store = loadKeyStore();
  return Object.values(store.keys).map(({ key: _, ...info }) => info);
}

// Express 中间件：API Key 认证
export function authMiddleware(req: Request, res: Response, next: NextFunction): void {
  // 从请求头获取 API Key
  const authHeader = req.headers.authorization;

  if (!authHeader) {
    res.status(401).json({
      success: false,
      error: '缺少 API Key，请在 Authorization 头中提供'
    });
    return;
  }

  // 支持 "Bearer <key>" 或直接 "<key>" 格式
  let apiKey = authHeader;
  if (authHeader.toLowerCase().startsWith('bearer ')) {
    apiKey = authHeader.substring(7);
  }

  const validation = validateApiKey(apiKey);

  if (!validation.valid) {
    res.status(401).json({
      success: false,
      error: '无效的 API Key 或该 Key 已被吊销'
    });
    return;
  }

  // 将认证信息附加到请求对象
  (req as any).apiKeyInfo = {
    name: validation.name,
    rateLimitPerMinute: validation.rate_limit_per_minute,
    rateLimitPerHour: validation.rate_limit_per_hour
  };

  next();
}

// 可选的认证中间件（不强制认证，但附加信息如果提供）
export function optionalAuthMiddleware(req: Request, res: Response, next: NextFunction): void {
  const authHeader = req.headers.authorization;

  if (!authHeader) {
    next();
    return;
  }

  let apiKey = authHeader;
  if (authHeader.toLowerCase().startsWith('bearer ')) {
    apiKey = authHeader.substring(7);
  }

  const validation = validateApiKey(apiKey);

  if (validation.valid) {
    (req as any).apiKeyInfo = {
      name: validation.name,
      rateLimitPerMinute: validation.rate_limit_per_minute,
      rateLimitPerHour: validation.rate_limit_per_hour
    };
  }

  next();
}
