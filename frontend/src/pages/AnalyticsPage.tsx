import React, { useEffect, useState } from 'react';
import { Card } from '../components/common/Card';
import { BenchmarkDetail, BenchmarkSummaryItem, PREDICTORS_INFO } from '../types';
import { api } from '../services/api';
import {
  Play,
  Clock,
  RefreshCw,
  FileSpreadsheet,
  FileCode,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';

export const AnalyticsPage: React.FC = () => {
  const [runs, setRuns] = useState<BenchmarkSummaryItem[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string>('');
  const [selectedDetail, setSelectedDetail] = useState<BenchmarkDetail | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [isExecuting, setIsExecuting] = useState<boolean>(false);

  const fetchRuns = async () => {
    setIsLoading(true);
    try {
      const data = await api.getBenchmarkResults();
      setRuns(data);
      if (data.length > 0 && !selectedRunId) {
        setSelectedRunId(data[0].run_id);
      }
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchRuns();
  }, []);

  useEffect(() => {
    if (selectedRunId) {
      api.getBenchmarkDetail(selectedRunId).then(setSelectedDetail).catch(() => {});
    }
  }, [selectedRunId]);

  const handleRunNewBenchmark = async () => {
    setIsExecuting(true);
    try {
      const res = await api.runBenchmark({
        length: 200,
        seed: 12345,
        timing: true,
        generate_plots: true,
      });
      await fetchRuns();
      setSelectedRunId(res.run_id);
    } catch (err: any) {
      alert(`Benchmark execution failed: ${err.message}`);
    } finally {
      setIsExecuting(false);
    }
  };

  // Prepare chart data from detail rows
  const chartData = React.useMemo(() => {
    if (!selectedDetail) return [];
    const workloadMap: Record<string, any> = {};

    selectedDetail.rows.forEach((row) => {
      if (!workloadMap[row.workload]) {
        workloadMap[row.workload] = { workload: row.workload.replace('_', ' ') };
      }
      workloadMap[row.workload][row.predictor] = row.accuracy_percent;
    });

    return Object.values(workloadMap);
  }, [selectedDetail]);

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-100 tracking-tight">Comparative Benchmarks & Analytics</h2>
          <p className="text-xs text-slate-400 mt-1">
            Execute batch benchmarks across all synthetic workloads, compare accuracy distributions, and export raw logs.
          </p>
        </div>

        <button
          onClick={handleRunNewBenchmark}
          disabled={isExecuting}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-medium text-xs shadow-lg shadow-indigo-600/30 transition-all"
        >
          <Play className="w-3.5 h-3.5 fill-current" />
          {isExecuting ? 'Running Benchmark...' : 'Run Comparative Benchmark'}
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Runs List Sidebar */}
        <Card
          title="Completed Runs"
          subtitle="Saved in results/comparison"
          action={
            <button
              onClick={fetchRuns}
              className="p-1 rounded text-slate-400 hover:text-white"
              title="Refresh list"
            >
              <RefreshCw className={`w-3 h-3 ${isLoading ? 'animate-spin' : ''}`} />
            </button>
          }
        >
          <div className="space-y-2 max-h-[500px] overflow-y-auto pr-1">
            {runs.length === 0 ? (
              <p className="text-xs text-slate-500 py-4 text-center">No runs found.</p>
            ) : (
              runs.map((r) => (
                <div
                  key={r.run_id}
                  onClick={() => setSelectedRunId(r.run_id)}
                  className={`p-3 rounded-lg border cursor-pointer transition-all ${
                    selectedRunId === r.run_id
                      ? 'bg-indigo-950/60 border-indigo-500 text-indigo-200'
                      : 'bg-surface-elevated/40 border-border-subtle hover:bg-surface-elevated text-slate-300'
                  }`}
                >
                  <div className="font-mono text-xs font-semibold">{r.run_id}</div>
                  <div className="flex items-center gap-2 mt-1 text-[10px] text-slate-400">
                    <Clock className="w-3 h-3" />
                    <span>{r.created_at?.slice(0, 19).replace('T', ' ') || 'Archived'}</span>
                  </div>
                  <div className="flex items-center gap-1.5 mt-2">
                    {r.has_csv && <span className="text-[9px] px-1 rounded bg-slate-800 text-slate-300">CSV</span>}
                    {r.has_json && <span className="text-[9px] px-1 rounded bg-slate-800 text-slate-300">JSON</span>}
                    {r.has_plots && <span className="text-[9px] px-1 rounded bg-slate-800 text-slate-300">PNG</span>}
                  </div>
                </div>
              ))
            )}
          </div>
        </Card>

        {/* Run Details and Visualizations */}
        <div className="lg:col-span-3 space-y-6">
          {selectedDetail ? (
            <>
              {/* Header and Download Bar */}
              <Card
                title={`Run: ${selectedDetail.run_id}`}
                subtitle={`Length: ${selectedDetail.metadata.length} branches per workload | Seed: ${selectedDetail.metadata.seed}`}
                action={
                  <div className="flex items-center gap-2">
                    <a
                      href={api.getExportUrl(selectedDetail.run_id, 'csv')}
                      download
                      className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface-elevated hover:bg-surface-hover text-slate-200 border border-border-subtle text-xs font-mono transition-all"
                    >
                      <FileSpreadsheet className="w-3.5 h-3.5 text-emerald-400" /> Export CSV
                    </a>
                    <a
                      href={api.getExportUrl(selectedDetail.run_id, 'json')}
                      download
                      className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface-elevated hover:bg-surface-hover text-slate-200 border border-border-subtle text-xs font-mono transition-all"
                    >
                      <FileCode className="w-3.5 h-3.5 text-sky-400" /> Export JSON
                    </a>
                  </div>
                }
              >
                {/* Overall Pooled Summary Cards */}
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
                  {Object.entries(selectedDetail.overall).map(([key, stat]) => {
                    const info = PREDICTORS_INFO[key] || {
                      label: key,
                      color: '#38BDF8',
                    };
                    return (
                      <div
                        key={key}
                        className="p-3 rounded-lg bg-surface-elevated border border-border-subtle text-center"
                      >
                        <span className="text-[11px] font-medium text-slate-400 block truncate">
                          {info.label}
                        </span>
                        <span
                          className="font-mono text-lg font-bold block mt-1"
                          style={{ color: info.color }}
                        >
                          {stat.accuracy_percent.toFixed(1)}%
                        </span>
                        <span className="text-[10px] font-mono text-slate-500">
                          {stat.correct_predictions}/{stat.total_branches}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </Card>

              {/* Grouped Workload Accuracy Chart */}
              <Card
                title="Workload Performance Distribution"
                subtitle="Accuracy comparison across individual workloads in this benchmark"
              >
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData} margin={{ top: 20, right: 10, left: -20, bottom: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" vertical={false} />
                      <XAxis dataKey="workload" stroke="#64748B" fontSize={10} tickLine={false} />
                      <YAxis stroke="#64748B" fontSize={11} domain={[0, 100]} tickLine={false} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#111827',
                          borderColor: '#2E3F5B',
                          borderRadius: '8px',
                          color: '#F8FAFC',
                          fontSize: '12px',
                        }}
                      />
                      <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
                      <Bar dataKey="perceptron" name="Perceptron" fill="#38BDF8" radius={[2, 2, 0, 0]} />
                      <Bar dataKey="adaptive" name="Adaptive" fill="#F59E0B" radius={[2, 2, 0, 0]} />
                      <Bar dataKey="hysteresis" name="Hysteresis" fill="#10B981" radius={[2, 2, 0, 0]} />
                      <Bar dataKey="meta_perceptron" name="Meta" fill="#E879F9" radius={[2, 2, 0, 0]} />
                      <Bar dataKey="three_bit_fsm" name="3-Bit FSM" fill="#818CF8" radius={[2, 2, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              {/* Full Tabular Matrix */}
              <Card title="Raw Results Table" subtitle="Detailed branch statistics per workload">
                <div className="overflow-x-auto max-h-80">
                  <table className="w-full text-left font-mono text-xs">
                    <thead className="sticky top-0 bg-surface">
                      <tr className="border-b border-border-subtle text-slate-400 text-[11px]">
                        <th className="py-2.5 px-3">Workload</th>
                        <th className="py-2.5 px-3">Predictor</th>
                        <th className="py-2.5 px-3 text-right">Branches</th>
                        <th className="py-2.5 px-3 text-right">Correct</th>
                        <th className="py-2.5 px-3 text-right">Wrong</th>
                        <th className="py-2.5 px-3 text-right">Accuracy</th>
                        <th className="py-2.5 px-3 text-right">Exec (ms)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border-subtle/50">
                      {selectedDetail.rows.map((row, idx) => (
                        <tr key={idx} className="hover:bg-surface-elevated/40">
                          <td className="py-2 px-3 text-slate-300 font-semibold">{row.workload}</td>
                          <td className="py-2 px-3 text-slate-200">{row.predictor_label}</td>
                          <td className="py-2 px-3 text-right text-slate-400">{row.total_branches}</td>
                          <td className="py-2 px-3 text-right text-emerald-400">{row.correct_predictions}</td>
                          <td className="py-2 px-3 text-right text-rose-400">{row.incorrect_predictions}</td>
                          <td className="py-2 px-3 text-right font-bold text-slate-100">
                            {row.accuracy_percent.toFixed(1)}%
                          </td>
                          <td className="py-2 px-3 text-right text-slate-400">
                            {row.execution_time_ms ? row.execution_time_ms.toFixed(2) : '-'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>
            </>
          ) : (
            <Card className="text-center py-12 text-slate-500 text-xs">
              Select a benchmark run from the sidebar to inspect detailed metrics.
            </Card>
          )}
        </div>
      </div>
    </div>
  );
};
