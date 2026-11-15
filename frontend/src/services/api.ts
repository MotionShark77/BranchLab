/** HTTP Client for BranchLab FastAPI Backend. */

import {
  BenchmarkDetail,
  BenchmarkSummaryItem,
  OperatingMode,
  SerialPortInfo,
  SystemStatus,
  WorkloadInfo,
  WorkloadPreview,
} from '../types';

const API_BASE = '/api';

async function request<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
    ...options,
  });

  if (!response.ok) {
    let errorMessage = `HTTP ${response.status}: ${response.statusText}`;
    try {
      const errorJson = await response.json();
      if (errorJson.message) errorMessage = errorJson.message;
      else if (errorJson.detail) errorMessage = errorJson.detail;
    } catch {
      // Keep default message
    }
    throw new Error(errorMessage);
  }

  return response.json();
}

export const api = {
  // System
  getHealth: () => request<{ status: string; timestamp: string; version: string }>('/system/health'),
  getStatus: () => request<SystemStatus>('/system/status'),

  // Hardware Management
  getPorts: async () => {
    const data = await request<{ ports: SerialPortInfo[]; count: number }>('/hardware/ports');
    return data.ports;
  },
  connectHardware: (port: string, baudrate: number = 9600, timeout: number = 2.0) =>
    request<{
      success: boolean;
      mode: OperatingMode;
      port: string;
      ping_response: string;
      message: string;
    }>('/hardware/connect', {
      method: 'POST',
      body: JSON.stringify({ port, baudrate, timeout }),
    }),
  disconnect: () =>
    request<{ success: boolean; mode: OperatingMode; message: string }>('/hardware/disconnect', {
      method: 'POST',
    }),

  // Software Simulation
  initSimulation: (predictor: string = 'three_bit_fsm') =>
    request<{
      success: boolean;
      mode: OperatingMode;
      is_simulated: boolean;
      ping_response: string;
      telemetry_notice: string;
      message: string;
    }>('/simulation/init', {
      method: 'POST',
      body: JSON.stringify({ predictor }),
    }),

  // Workloads
  getWorkloads: async () => {
    const data = await request<{ workloads: WorkloadInfo[]; count: number }>('/workloads');
    return data.workloads;
  },
  previewWorkload: (workload_id: string, length: number = 20, seed: number = 12345) =>
    request<WorkloadPreview>('/workloads/preview', {
      method: 'POST',
      body: JSON.stringify({ workload_id, length, seed }),
    }),

  // Benchmarking
  runBenchmark: (config: {
    workloads?: string[];
    predictors?: string[];
    length?: number;
    seed?: number;
    timing?: boolean;
    generate_plots?: boolean;
  }) =>
    request<{
      run_id: string;
      status: string;
      length: number;
      seed: number;
      predictors: string[];
      workloads: string[];
      overall_summary: any;
      message: string;
    }>('/benchmark/run', {
      method: 'POST',
      body: JSON.stringify(config),
    }),
  getBenchmarkResults: async () => {
    const data = await request<{ runs: BenchmarkSummaryItem[]; count: number }>('/benchmark/results');
    return data.runs;
  },
  getBenchmarkDetail: (run_id: string) => request<BenchmarkDetail>(`/benchmark/results/${run_id}`),
  getExportUrl: (run_id: string, format: 'csv' | 'json') => `/api/benchmark/export/${run_id}/${format}`,
};
