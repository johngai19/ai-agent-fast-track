// 第 5 章：超时与重试。只对可恢复错误重试（网络错误、服务端
// 5xx、超时），参数错误一类不可恢复错误直接抛出。
// 退避间隔按指数增长并加随机抖动，避免多个客户端同时重试。

export function isTransient(error: unknown): boolean {
  if (error instanceof Error) {
    if (error.name === "AbortError" || error.name === "TimeoutError") {
      return true;
    }
    const msg = error.message.toLowerCase();
    return /fetch failed|econnreset|socket|timed? ?out|network/
      .test(msg) || /\b(429|500|502|503|504)\b/.test(msg);
  }
  return false;
}

export async function withTimeoutRetry<T>(
  fn: (signal: AbortSignal) => Promise<T>,
  options: { timeoutMs?: number; maxAttempts?: number;
             baseDelayMs?: number } = {},
): Promise<T> {
  const timeoutMs = options.timeoutMs ?? 30_000;
  const maxAttempts = options.maxAttempts ?? 3;
  const baseDelayMs = options.baseDelayMs ?? 500;
  let lastError: unknown;
  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    try {
      return await fn(AbortSignal.timeout(timeoutMs));
    } catch (error) {
      lastError = error;
      if (!isTransient(error) || attempt === maxAttempts) throw error;
      const delay = baseDelayMs * 2 ** (attempt - 1)
        + Math.floor(Math.random() * 200);
      console.log(`attempt ${attempt} failed (${(error as Error).name}), ` +
        `retry in ${delay}ms`);
      await new Promise((r) => setTimeout(r, delay));
    }
  }
  throw lastError;
}
