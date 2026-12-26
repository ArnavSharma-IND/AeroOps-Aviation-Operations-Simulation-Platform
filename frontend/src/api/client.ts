/** Central typed client for the AeroOps /api/v1 FastAPI backend. */

import type {
  ErrorEnvelope,
  ExperimentRun,
  HealthResponse,
  JobStatusResponse,
  PaginatedResponse,
  ResultResponse,
  ScenarioDetail,
  ScenarioSummary,
  SimulationRun,
  SubmitExperimentPayload,
  SubmitSimulationPayload,
} from "./types";

const BASE_URL_STORAGE_KEY = "aeroops_api_base_url";

export function getApiBaseUrl(): string {
  const stored =
    typeof window !== "undefined" ? window.localStorage.getItem(BASE_URL_STORAGE_KEY) : null;
  const envBase = import.meta.env.VITE_API_BASE_URL as string | undefined;
  return (stored || envBase || "/api/v1").replace(/\/+$/, "");
}

export function setApiBaseUrl(url: string): void {
  if (typeof window !== "undefined") {
    if (!url.trim()) {
      window.localStorage.removeItem(BASE_URL_STORAGE_KEY);
    } else {
      window.localStorage.setItem(BASE_URL_STORAGE_KEY, url.trim().replace(/\/+$/, ""));
    }
  }
}

export class ApiError extends Error {
  statusCode: number;
  errorCode: string;

  constructor(message: string, statusCode: number, errorCode = "API_ERROR") {
    super(message);
    this.name = "ApiError";
    this.statusCode = statusCode;
    this.errorCode = errorCode;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const url = `${getApiBaseUrl()}${path}`;
  const response = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    let code = "HTTP_ERROR";
    try {
      const body = (await response.json()) as Partial<ErrorEnvelope>;
      if (body.detail) detail = body.detail;
      if (body.error) code = body.error;
    } catch {
      // keep fallback detail
    }
    throw new ApiError(detail, response.status, code);
  }
  return (await response.json()) as T;
}

export const aeroopsApi = {
  health: () => request<HealthResponse>("/health"),

  listScenarios: (offset = 0, limit = 50) =>
    request<PaginatedResponse<ScenarioSummary>>(`/scenarios?offset=${offset}&limit=${limit}`),

  getScenario: (scenarioId: string) =>
    request<ScenarioDetail>(`/scenarios/${encodeURIComponent(scenarioId)}`),

  createScenario: (scenario: Record<string, unknown>) =>
    request<ScenarioDetail>("/scenarios", {
      method: "POST",
      body: JSON.stringify({ scenario }),
    }),

  listSimulations: (offset = 0, limit = 50) =>
    request<PaginatedResponse<SimulationRun>>(`/simulations?offset=${offset}&limit=${limit}`),

  getSimulation: (simulationId: string) =>
    request<SimulationRun>(`/simulations/${encodeURIComponent(simulationId)}`),

  getSimulationStatus: (simulationId: string) =>
    request<JobStatusResponse>(`/simulations/${encodeURIComponent(simulationId)}/status`),

  getSimulationResults: (simulationId: string) =>
    request<ResultResponse>(`/simulations/${encodeURIComponent(simulationId)}/results`),

  submitSimulation: (payload: SubmitSimulationPayload) =>
    request<SimulationRun>("/simulations", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listExperiments: (offset = 0, limit = 50) =>
    request<PaginatedResponse<ExperimentRun>>(`/experiments?offset=${offset}&limit=${limit}`),

  getExperiment: (experimentId: string) =>
    request<ExperimentRun>(`/experiments/${encodeURIComponent(experimentId)}`),

  getExperimentStatus: (experimentId: string) =>
    request<JobStatusResponse>(`/experiments/${encodeURIComponent(experimentId)}/status`),

  getExperimentResults: (experimentId: string, includeReplications = true) =>
    request<ResultResponse>(
      `/experiments/${encodeURIComponent(experimentId)}/results?include_replications=${includeReplications}`
    ),

  submitExperiment: (payload: SubmitExperimentPayload) =>
    request<ExperimentRun>("/experiments", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getResult: (resultId: string, includeReplications = false) =>
    request<ResultResponse>(
      `/results/${encodeURIComponent(resultId)}?include_replications=${includeReplications}`
    ),
};
