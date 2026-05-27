import {
  BenchmarkRunArtifact,
  BenchmarkRunRecord,
  BenchmarkRunRequest,
  BenchmarkRunResult,
  BenchmarkStreamEvent,
  HallucinationCase,
  LeaderboardEntry,
  StreamEvent,
  VerificationResult
} from "@/lib/types";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL ??
  (process.env.NODE_ENV === "development" ? "http://localhost:8000" : "");

class StreamRequestError extends Error {
  constructor(message: string, public readonly payload?: Record<string, unknown>) {
    super(message);
    this.name = "StreamRequestError";
  }
}

function getApiUrl() {
  if (API_URL) {
    return API_URL;
  }
  throw new Error("NEXT_PUBLIC_API_URL is not configured.");
}

async function fetchJson<T>(path: string): Promise<T> {
  const response = await fetch(`${getApiUrl()}${path}`, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

async function getResponseError(response: Response, fallback: string): Promise<Error> {
  try {
    const text = await response.text();
    if (!text.trim()) {
      return new Error(fallback);
    }

    const payload = JSON.parse(text) as { detail?: string };
    if (payload.detail) {
      return new Error(payload.detail);
    }
  } catch {
    return new Error(fallback);
  }

  return new Error(fallback);
}

export async function getCases(): Promise<HallucinationCase[]> {
  return fetchJson<HallucinationCase[]>("/api/cases");
}

export async function getLeaderboard(): Promise<LeaderboardEntry[]> {
  return fetchJson<LeaderboardEntry[]>("/api/leaderboard");
}

export async function runBenchmark(input: BenchmarkRunRequest): Promise<BenchmarkRunResult> {
  const response = await fetch(`${getApiUrl()}/api/benchmark/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input)
  });
  if (!response.ok) {
    throw new Error(`Benchmark failed: ${response.status}`);
  }
  return response.json() as Promise<BenchmarkRunResult>;
}

export async function getBenchmarkHistory(): Promise<BenchmarkRunRecord[]> {
  return fetchJson<BenchmarkRunRecord[]>("/api/benchmark/history");
}

export async function getBenchmarkArtifact(runId: string): Promise<BenchmarkRunArtifact> {
  return fetchJson<BenchmarkRunArtifact>(`/api/benchmark/history/${runId}`);
}

export async function streamBenchmark(
  input: BenchmarkRunRequest,
  handlers: {
    onEvent?: (event: BenchmarkStreamEvent) => void;
    onResult?: (result: BenchmarkRunRecord) => void;
  }
) {
  const response = await fetch(`${getApiUrl()}/api/benchmark/run/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input)
  });
  if (!response.ok) {
    throw await getResponseError(response, `Benchmark stream failed: ${response.status}`);
  }
  if (!response.body) {
    throw new Error("Benchmark stream failed: empty response body.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) {
      break;
    }
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";
    for (const line of lines) {
      if (!line.trim()) continue;
      const event = JSON.parse(line) as BenchmarkStreamEvent;
      handlers.onEvent?.(event);
      if (event.type === "error") {
        throw new StreamRequestError(event.message, event.payload);
      }
      if (event.type === "result") {
        handlers.onResult?.(event.payload as unknown as BenchmarkRunRecord);
      }
    }
  }

  const trailingLine = buffer.trim();
  if (trailingLine) {
    const event = JSON.parse(trailingLine) as BenchmarkStreamEvent;
    handlers.onEvent?.(event);
    if (event.type === "error") {
      throw new StreamRequestError(event.message, event.payload);
    }
    if (event.type === "result") {
      handlers.onResult?.(event.payload as unknown as BenchmarkRunRecord);
    }
  }
}

export async function streamVerification(
  input: { question?: string; case_id?: string; deep_verify?: boolean },
  handlers: {
    onEvent?: (event: StreamEvent) => void;
    onResult?: (result: VerificationResult) => void;
  }
) {
  const response = await fetch(`${getApiUrl()}/api/verify/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input)
  });

  if (!response.ok) {
    throw await getResponseError(response, `Verification stream failed: ${response.status}`);
  }
  if (!response.body) {
    throw new Error("Verification stream failed: empty response body.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) {
      break;
    }
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";

    for (const line of lines) {
      if (!line.trim()) continue;
      const event = JSON.parse(line) as StreamEvent & { payload?: VerificationResult };
      handlers.onEvent?.(event);
      if (event.type === "error") {
        throw new StreamRequestError(event.message, event.payload);
      }
      if (event.type === "result" && event.payload) {
        handlers.onResult?.(event.payload as unknown as VerificationResult);
      }
    }
  }

  const trailingLine = buffer.trim();
  if (trailingLine) {
    const event = JSON.parse(trailingLine) as StreamEvent & { payload?: VerificationResult };
    handlers.onEvent?.(event);
    if (event.type === "error") {
      throw new StreamRequestError(event.message, event.payload);
    }
    if (event.type === "result" && event.payload) {
      handlers.onResult?.(event.payload as unknown as VerificationResult);
    }
  }
}
