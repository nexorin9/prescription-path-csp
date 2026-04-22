/**
 * 限流中间件
 * 基于滑动窗口的请求限流
 */

import { Request, Response, NextFunction } from 'express';
import * as fs from 'fs';
import * as path from 'path';

// 请求记录结构
interface RequestRecord {
  timestamps: number[];
}

// 限流存储结构
interface RateLimitStore {
  records: {
    [key: string]: RequestRecord;
  }
}

// 存储文件路径
const STORE_FILE = path.join(__dirname, '..', '..', 'data', 'rate_limit.json');

// 滑动窗口清理间隔（秒）
const CLEANUP_INTERVAL = 3600; // 1小时

// 上次清理时间
let lastCleanup = Date.now();

// 加载限流记录
function loadStore(): RateLimitStore {
  try {
    if (fs.existsSync(STORE_FILE)) {
      const data = fs.readFileSync(STORE_FILE, 'utf-8');
      return JSON.parse(data);
    }
  } catch (error) {
    console.error('Failed to load rate limit store:', error);
  }
  return { records: {} };
}

// 保存限流记录
function saveStore(store: RateLimitStore): void {
  try {
    const dir = path.dirname(STORE_FILE);
    if (!fs.existsSync(dir)) {
      fs.mkdirSync(dir, { recursive: true });
    }
    fs.writeFileSync(STORE_FILE, JSON.stringify(store, null, 2));
  } catch (error) {
    console.error('Failed to save rate limit store:', error);
  }
}

// 清理过期记录
function cleanupExpiredRecords(store: RateLimitStore, windowMs: number): void {
  const now = Date.now();
  const cutoff = now - windowMs;

  for (const key in store.records) {
    store.records[key].timestamps = store.records[key].timestamps.filter(ts => ts > cutoff);

    // 删除空记录
    if (store.records[key].timestamps.length === 0) {
      delete store.records[key];
    }
  }

  // 定期全量清理
  if (now - lastCleanup > CLEANUP_INTERVAL * 1000) {
    for (const key in store.records) {
      // 保留所有窗口外的记录不清理，由各窗口自行清理
    }
    lastCleanup = now;
  }
}

// 获取客户端标识
function getClientKey(req: Request): string {
  // 优先使用 API Key 标识
  const apiKeyInfo = (req as any).apiKeyInfo;
  if (apiKeyInfo && apiKeyInfo.name) {
    return `key:${apiKeyInfo.name}`;
  }

  // 否则使用 IP 地址
  const ip = req.ip || req.connection.remoteAddress || 'unknown';
  return `ip:${ip}`;
}

// 记录请求
function recordRequest(store: RateLimitStore, clientKey: string, now: number): void {
  if (!store.records[clientKey]) {
    store.records[clientKey] = { timestamps: [] };
  }
  store.records[clientKey].timestamps.push(now);
}

// 限流中间件工厂
export function rateLimitMiddleware(options: {
  windowMs: number;
  max: number;
  message?: string;
  skip?: (req: Request) => boolean;
}) {
  const {
    windowMs,
    max,
    message = '请求过于频繁，请稍后再试',
    skip
  } = options;

  return (req: Request, res: Response, next: NextFunction): void => {
    // 检查是否跳过限流
    if (skip && skip(req)) {
      next();
      return;
    }

    const store = loadStore();
    const clientKey = getClientKey(req);
    const now = Date.now();
    const windowStart = now - windowMs;

    // 清理过期记录
    cleanupExpiredRecords(store, windowMs);

    // 获取当前窗口内的请求数
    const timestamps = store.records[clientKey]?.timestamps.filter(ts => ts > windowStart) || [];

    if (timestamps.length >= max) {
      // 计算距离下次可请求的时间
      const oldestTimestamp = Math.min(...timestamps);
      const retryAfter = Math.ceil((oldestTimestamp + windowMs - now) / 1000);

      res.status(429).set({
        'Content-Type': 'application/json',
        'Retry-After': String(Math.max(1, retryAfter)),
        'X-RateLimit-Limit': String(max),
        'X-RateLimit-Remaining': '0',
        'X-RateLimit-Reset': String(Math.ceil((oldestTimestamp + windowMs) / 1000))
      }).json({
        success: false,
        error: message,
        retry_after: Math.max(1, retryAfter)
      });
      return;
    }

    // 记录请求
    recordRequest(store, clientKey, now);
    saveStore(store);

    // 设置响应头
    res.set({
      'X-RateLimit-Limit': String(max),
      'X-RateLimit-Remaining': String(Math.max(0, max - timestamps.length - 1)),
      'X-RateLimit-Reset': String(Math.ceil((now + windowMs) / 1000))
    });

    next();
  };
}

// 每分钟限流中间件
export function perMinuteRateLimit(max?: number) {
  return rateLimitMiddleware({
    windowMs: 60 * 1000, // 1分钟
    max: max || 60,
    message: '请求过于频繁，请等待一分钟后重试'
  });
}

// 每小时限流中间件
export function perHourRateLimit(max?: number) {
  return rateLimitMiddleware({
    windowMs: 60 * 60 * 1000, // 1小时
    max: max || 1000,
    message: '请求过于频繁，请等待一小时后重试'
  });
}

// 组合限流中间件（同时应用每分钟和每小时限制）
export function combinedRateLimit(options?: {
  perMinute?: number;
  perHour?: number;
}) {
  const perMinute = options?.perMinute || 60;
  const perHour = options?.perHour || 1000;

  return (req: Request, res: Response, next: NextFunction): void => {
    const apiKeyInfo = (req as any).apiKeyInfo;

    // 如果有 API Key 配置，使用 API Key 特定的限流配置
    const minuteMax = apiKeyInfo?.rateLimitPerMinute || perMinute;
    const hourMax = apiKeyInfo?.rateLimitPerHour || perHour;

    const store = loadStore();
    const clientKey = getClientKey(req);
    const now = Date.now();

    // 清理过期记录
    cleanupExpiredRecords(store, Math.max(60 * 60 * 1000, perHour * 2 * 1000));

    // 检查每小时限制
    const hourWindowStart = now - 60 * 60 * 1000;
    const hourTimestamps = store.records[clientKey]?.timestamps.filter(ts => ts > hourWindowStart) || [];

    if (hourTimestamps.length >= hourMax) {
      const oldestHourTimestamp = Math.min(...hourTimestamps);
      const retryAfter = Math.ceil((oldestHourTimestamp + 60 * 60 * 1000 - now) / 1000);

      res.status(429).set({
        'Content-Type': 'application/json',
        'Retry-After': String(Math.max(1, retryAfter)),
        'X-RateLimit-Limit': String(hourMax),
        'X-RateLimit-Remaining': '0',
        'X-RateLimit-Reset': String(Math.ceil((oldestHourTimestamp + 60 * 60 * 1000) / 1000)),
        'X-RateLimit-Policy': `hour=${hourMax}`
      }).json({
        success: false,
        error: '请求过于频繁，请等待一小时后重试',
        retry_after: Math.max(1, retryAfter)
      });
      return;
    }

    // 检查每分钟限制
    const minuteWindowStart = now - 60 * 1000;
    const minuteTimestamps = hourTimestamps.filter(ts => ts > minuteWindowStart);

    if (minuteTimestamps.length >= minuteMax) {
      const oldestMinuteTimestamp = Math.min(...minuteTimestamps);
      const retryAfter = Math.ceil((oldestMinuteTimestamp + 60 * 1000 - now) / 1000);

      res.status(429).set({
        'Content-Type': 'application/json',
        'Retry-After': String(Math.max(1, retryAfter)),
        'X-RateLimit-Limit': String(minuteMax),
        'X-RateLimit-Remaining': '0',
        'X-RateLimit-Reset': String(Math.ceil((oldestMinuteTimestamp + 60 * 1000) / 1000)),
        'X-RateLimit-Policy': `minute=${minuteMax};hour=${hourMax}`
      }).json({
        success: false,
        error: '请求过于频繁，请等待一分钟后重试',
        retry_after: Math.max(1, retryAfter)
      });
      return;
    }

    // 记录请求
    recordRequest(store, clientKey, now);
    saveStore(store);

    // 设置响应头
    res.set({
      'X-RateLimit-Limit': String(hourMax),
      'X-RateLimit-Remaining': String(Math.max(0, hourMax - hourTimestamps.length - 1)),
      'X-RateLimit-Reset': String(Math.ceil((now + 60 * 60 * 1000) / 1000)),
      'X-RateLimit-Policy': `minute=${minuteMax};hour=${hourMax}`
    });

    next();
  };
}

// 获取当前限流状态
export function getRateLimitStatus(req: Request): {
  client_key: string;
  minute_remaining: number;
  hour_remaining: number;
  minute_reset: number;
  hour_reset: number;
} {
  const store = loadStore();
  const clientKey = getClientKey(req);
  const now = Date.now();

  const hourWindowStart = now - 60 * 60 * 1000;
  const minuteWindowStart = now - 60 * 1000;

  const hourTimestamps = store.records[clientKey]?.timestamps.filter(ts => ts > hourWindowStart) || [];
  const minuteTimestamps = hourTimestamps.filter(ts => ts > minuteWindowStart);

  const apiKeyInfo = (req as any).apiKeyInfo;
  const minuteMax = apiKeyInfo?.rateLimitPerMinute || 60;
  const hourMax = apiKeyInfo?.rateLimitPerHour || 1000;

  const oldestMinute = minuteTimestamps.length > 0 ? Math.min(...minuteTimestamps) : now;
  const oldestHour = hourTimestamps.length > 0 ? Math.min(...hourTimestamps) : now;

  return {
    client_key: clientKey,
    minute_remaining: Math.max(0, minuteMax - minuteTimestamps.length),
    hour_remaining: Math.max(0, hourMax - hourTimestamps.length),
    minute_reset: Math.ceil((oldestMinute + 60 * 1000) / 1000),
    hour_reset: Math.ceil((oldestHour + 60 * 60 * 1000) / 1000)
  };
}
