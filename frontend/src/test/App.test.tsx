import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AppRoutes } from "../App";
import { aeroopsApi, ApiError } from "../api/client";

function renderAt(initialRoute = "/") {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[initialRoute]}>
        <AppRoutes />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

const mockFetch = vi.fn();

beforeEach(() => {
  mockFetch.mockReset();
  globalThis.fetch = mockFetch as unknown as typeof fetch;
});

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve(
    new Response(JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    })
  );
}

describe("AeroOps Cinematic Frontend", () => {
  it("renders cinematic landing page with exact video, poster, and CTAs", () => {
    const { container } = renderAt("/");
    expect(screen.getByRole("heading", { name: "AEROOPS" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Launch Platform" })).toHaveAttribute(
      "href",
      "/overview"
    );
    expect(screen.getByRole("link", { name: "Explore Research" })).toHaveAttribute(
      "href",
      "/comparison"
    );
    const video = container.querySelector("video");
    expect(video).not.toBeNull();
    expect(video?.getAttribute("src")).toContain("hf_20260806_133255_956f653f");
    expect(video?.getAttribute("poster")).toContain("hf_20260806_132328_5f9029c8");
  });

  it("renders overview dashboard and shows API ONLINE badge", async () => {
    mockFetch.mockImplementation((url: string) => {
      if (url.endsWith("/health")) {
        return jsonResponse({
          status: "ok",
          api_version: "0.1.0",
          database: "connected",
          in_flight_jobs: 0,
          max_workers: 2,
          max_pending_jobs: 20,
          simulation_boundary: "Simulated",
        });
      }
      if (url.includes("/simulations")) {
        return jsonResponse({ items: [], total: 0, offset: 0, limit: 20 });
      }
      if (url.includes("/experiments")) {
        return jsonResponse({ items: [], total: 0, offset: 0, limit: 20 });
      }
      return jsonResponse({}, 404);
    });

    renderAt("/overview");
    expect(await screen.findByText("Operations Overview")).toBeInTheDocument();
    expect(await screen.findByText("API ONLINE")).toBeInTheDocument();
    expect(await screen.findByText("No completed simulation outputs yet")).toBeInTheDocument();
  });

  it("shows API OFFLINE and error state when backend fails", async () => {
    mockFetch.mockRejectedValue(new Error("Network down"));
    renderAt("/overview");
    expect(await screen.findByText("API OFFLINE")).toBeInTheDocument();
    expect(await screen.findByText("API Error")).toBeInTheDocument();
  });

  it("parses backend JSON error envelopes in ApiError", async () => {
    mockFetch.mockReturnValue(
      jsonResponse({ error: "HTTP_ERROR", detail: "Scenario not found", status_code: 404 }, 404)
    );
    await expect(aeroopsApi.getScenario("missing")).rejects.toThrow(ApiError);
  });

  it("validates simulation submission requires a scenario", async () => {
    const user = userEvent.setup();
    mockFetch.mockImplementation((url: string) => {
      if (url.endsWith("/health")) {
        return jsonResponse({
          status: "ok",
          api_version: "0.1.0",
          database: "connected",
          in_flight_jobs: 0,
          max_workers: 2,
          max_pending_jobs: 20,
          simulation_boundary: "Simulated",
        });
      }
      return jsonResponse({ items: [], total: 0, offset: 0, limit: 50 });
    });

    renderAt("/simulations");
    const btn = await screen.findByRole("button", { name: "Submit Simulation" });
    await user.click(btn);
    expect(
      await screen.findByText("Register or select a scenario before submitting.")
    ).toBeInTheDocument();
  });

  it("submits simulation payload through POST /api/v1/simulations", async () => {
    const user = userEvent.setup();
    let postedBody: unknown = null;
    mockFetch.mockImplementation((url: string, init?: RequestInit) => {
      if (url.endsWith("/health")) {
        return jsonResponse({
          status: "ok",
          api_version: "0.1.0",
          database: "connected",
          in_flight_jobs: 0,
          max_workers: 2,
          max_pending_jobs: 20,
          simulation_boundary: "Simulated",
        });
      }
      if (url.includes("/scenarios")) {
        return jsonResponse({
          items: [
            {
              scenario_id: "fixture_small",
              scenario_hash: "abc",
              description: "Test",
              num_flights: 24,
              num_runways: 1,
              provenance_tag: "SYNTHETIC_INPUT",
              created_at: "2026-12-25T00:00:00Z",
            },
          ],
          total: 1,
          offset: 0,
          limit: 50,
        });
      }
      if (url.endsWith("/simulations") && init?.method === "POST") {
        postedBody = JSON.parse(String(init.body));
        return jsonResponse(
          {
            simulation_id: "sim-123",
            scenario_id: "fixture_small",
            scenario_hash: "abc",
            policy_name: "EDF",
            lookahead_horizon_min: 60,
            seed: 42,
            arrival_jitter_sigma_min: 0,
            status: "QUEUED",
            error_message: null,
            result_id: null,
            provenance_json: {},
            code_version: "0.1.0",
            created_at: "2026-12-25T00:00:00Z",
            started_at: null,
            completed_at: null,
          },
          202
        );
      }
      return jsonResponse({ items: [], total: 0, offset: 0, limit: 50 });
    });

    renderAt("/simulations");
    const select = await screen.findByLabelText("Scheduling Policy");
    await user.selectOptions(select, "EDF");
    await user.click(screen.getByRole("button", { name: "Submit Simulation" }));

    await waitFor(() => {
      expect(postedBody).toMatchObject({
        scenario_id: "fixture_small",
        policy_name: "EDF",
        seed: 42,
      });
    });
  });

  it("renders unrecovered resilience state clearly without composite score", async () => {
    mockFetch.mockImplementation((url: string) => {
      if (url.endsWith("/health")) {
        return jsonResponse({
          status: "ok",
          api_version: "0.1.0",
          database: "connected",
          in_flight_jobs: 0,
          max_workers: 2,
          max_pending_jobs: 20,
          simulation_boundary: "Simulated",
        });
      }
      if (url.includes("/experiments?")) {
        return jsonResponse({
          items: [
            {
              experiment_id: "exp-1",
              description: "Test",
              status: "COMPLETED",
              master_seed: 2026,
              num_replications: 1,
              policy_names: ["FCFS"],
              error_message: null,
              result_id: "res-1",
              code_version: "0.1.0",
              created_at: "2026-12-25T00:00:00Z",
              started_at: null,
              completed_at: null,
            },
          ],
          total: 1,
          offset: 0,
          limit: 50,
        });
      }
      if (url.includes("/experiments/exp-1/results")) {
        return jsonResponse({
          result_id: "res-1",
          result_type: "EXPERIMENT",
          owner_id: "exp-1",
          output_tag: "SIMULATION_OUTPUT",
          summary: {},
          artifact_files: {},
          created_at: "2026-12-25T00:00:00Z",
          replications: [
            {
              scenario_key: "disrupted",
              policy_name: "FCFS",
              replication_idx: 0,
              seed: 1,
              mean_delay_min: 10,
              p95_delay_min: 20,
              max_delay_min: 30,
              mean_turnaround_min: 50,
              primary_delay_share: 0.4,
              reactionary_delay_share: 0.6,
              runway_utilisation: 0.5,
              stand_utilisation: 0.5,
              crew_utilisation: 0.5,
              peak_delay_degradation_min: 12.5,
              time_to_recovery_min: null,
              recovered: false,
              integral_delay_loss: 250.0,
              affected_flight_ratio: 0.75,
            },
          ],
        });
      }
      return jsonResponse({}, 404);
    });

    renderAt("/resilience");
    expect(await screen.findByText("Not recovered")).toBeInTheDocument();
    expect(screen.getByText("12.50")).toBeInTheDocument();
    expect(screen.getByText("75.0")).toBeInTheDocument();
  });

  it("renders policy comparison table and non-significant statistical output", async () => {
    mockFetch.mockImplementation((url: string) => {
      if (url.endsWith("/health")) {
        return jsonResponse({
          status: "ok",
          api_version: "0.1.0",
          database: "connected",
          in_flight_jobs: 0,
          max_workers: 2,
          max_pending_jobs: 20,
          simulation_boundary: "Simulated",
        });
      }
      if (url.includes("/experiments?")) {
        return jsonResponse({
          items: [
            {
              experiment_id: "exp-cmp",
              description: "Cmp",
              status: "COMPLETED",
              master_seed: 1,
              num_replications: 3,
              policy_names: ["FCFS", "EDF"],
              error_message: null,
              result_id: "res-cmp",
              code_version: "0.1.0",
              created_at: "2026-12-25T00:00:00Z",
              started_at: null,
              completed_at: null,
            },
          ],
          total: 1,
          offset: 0,
          limit: 50,
        });
      }
      if (url.includes("/experiments/exp-cmp/results")) {
        return jsonResponse({
          result_id: "res-cmp",
          result_type: "EXPERIMENT",
          owner_id: "exp-cmp",
          output_tag: "SIMULATION_OUTPUT",
          summary: {
            summary: {
              experiment_id: "exp-cmp",
              master_seed: 1,
              num_replications: 3,
              groups: [
                {
                  scenario_key: "baseline",
                  policy_name: "FCFS",
                  n_replications: 3,
                  mean_delay_min_mean: 2.0,
                  mean_delay_min_std: 0.2,
                  p95_delay_min_mean: 5.0,
                  p95_delay_min_std: 0.5,
                  max_delay_min_mean: 8.0,
                  mean_turnaround_min_mean: 55.0,
                  primary_delay_share_mean: 0.2,
                  reactionary_delay_share_mean: 0.8,
                  runway_utilisation_mean: 0.3,
                  stand_utilisation_mean: 0.4,
                  crew_utilisation_mean: 0.3,
                },
              ],
            },
            comparisons: [
              {
                metric_name: "baseline:mean_delay_min",
                policy_a: "EDF",
                policy_b: "FCFS",
                n_pairs: 3,
                mean_a: 2.0,
                mean_b: 2.0,
                mean_diff: 0.0,
                ci_95_low: 0.0,
                ci_95_high: 0.0,
                cohens_dz: null,
                paired_t_stat: null,
                paired_t_pvalue: null,
                wilcoxon_stat: 0.0,
                wilcoxon_pvalue: 1.0,
                holm_adjusted_pvalue: 1.0,
                significant_at_alpha: false,
                zero_variance_note: "Zero paired-difference variance.",
                alpha: 0.05,
              },
            ],
          },
          artifact_files: {},
          created_at: "2026-12-25T00:00:00Z",
        });
      }
      return jsonResponse({}, 404);
    });

    renderAt("/comparison");
    expect(await screen.findByText("EDF vs FCFS")).toBeInTheDocument();
    expect(await screen.findByText("N/A")).toBeInTheDocument();
    expect(await screen.findByText("1.0000")).toBeInTheDocument();
    expect(await screen.findByText("No")).toBeInTheDocument();
  });
});
