import React, { useEffect, useState } from 'react';
import { useBackend } from '../context/BackendContext';
import { Card } from '../components/common/Card';
import { Badge } from '../components/common/Badge';
import { LedIndicator } from '../components/common/LedIndicator';
import { FsmStateNode } from '../components/common/FsmStateNode';
import {
  ORDERED_PREDICTOR_KEYS,
  getPredictorMeta,
  getPredictorStats,
  BenchmarkDetail,
  BenchmarkSummaryItem,
} from '../types';
import { api } from '../services/api';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts';
import {
  Cpu,
  Layers,
  CheckCircle2,
  Clock,
  ArrowRight,
  TrendingUp,
  AlertCircle,
  Play,
} from 'lucide-react';
import { Link } from 'react-router-dom';

export const DashboardPage: React.FC = () => {
  const { status, isBackendOnline, latestStep, latestFsmBits } = useBackend();
  const [recentRuns, setRecentRuns] = useState<BenchmarkSummaryItem[]>([]);
  const [latestDetail, setLatestDetail] = useState<BenchmarkDetail | null>(null);
  const [chartData, setChartData] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    let isMounted = true;
    if (isBackendOnline) {
      setIsLoading(true);
      api
        .getBenchmarkResults()
        .then(async (runs) => {
          if (!isMounted) return;
          setRecentRuns(runs);
          if (runs.length > 0) {
            const detail = await api.getBenchmarkDetail(runs[0].run_id);
            if (!isMounted) return;
            setLatestDetail(detail);

            if (detail.overall) {
              const formatted = ORDERED_PREDICTOR_KEYS.map((key) => {
                const info = getPredictorMeta(key);
                const stats = getPredictorStats(detail.overall, key);
                return {
                  name: info.label,
                  key,
                  accuracy: stats ? stats.accuracy_percent : null,
                  correct: stats ? stats.correct_predictions : null,
                  total: stats ? stats.total_branches : null,
                  color: info.color,
                };
              });
              setChartData(formatted);
            }
          }
        })
        .catch(() => {})
        .finally(() => {
          if (isMounted) setIsLoading(false);
        });
    } else {
      setIsLoading(false);
    }
    return () => {
      isMounted = false;
    };
  }, [isBackendOnline]);

  // Dynamically reconcile peak accuracy from actual benchmark results
  const peakStats = React.useMemo(() => {
    if (!latestDetail || !latestDetail.overall) return null;
    let maxAcc = -1;
    let models: string[] = [];
    Object.entries(latestDetail.overall).forEach(([key, val]) => {
      const meta = getPredictorMeta(key);
      const label = meta.label || key;
      if (val.accuracy_percent > maxAcc) {
        maxAcc = val.accuracy_percent;
        models = [label];
      } else if (Math.abs(val.accuracy_percent - maxAcc) < 0.01) {
        if (!models.includes(label)) {
          models.push(label);
        }
      }
    });
    return {
      accuracy: maxAcc,
      modelNames: models.join(' / '),
      totalBranches: Object.values(latestDetail.overall)[0]?.total_branches || 0,
    };
  }, [latestDetail]);

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Top Banner & KPI Stat Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-sky-950/60 border border-sky-800/60 flex items-center justify-center shrink-0">
            <Cpu className="w-6 h-6 text-sky-400" />
          </div>
          <div>
            <p className="text-xs font-medium text-slate-400">Total Predictors</p>
            <h4 className="text-xl font-bold font-mono text-slate-100">5 Models</h4>
            <p className="text-[10px] text-slate-500 font-mono">4 Software + 1 Hardware FSM</p>
          </div>
        </Card>

        <Card className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-indigo-950/60 border border-indigo-800/60 flex items-center justify-center shrink-0">
            <Layers className="w-6 h-6 text-indigo-400" />
          </div>
          <div>
            <p className="text-xs font-medium text-slate-400">Hardware Subsystem</p>
            <h4 className="text-xl font-bold font-mono text-slate-100">
              {status?.mode === 'hardware' ? 'Hardware' : status?.mode === 'simulation' ? 'Simulation' : 'Disconnected'}
            </h4>
            <p className="text-[10px] text-slate-500 font-mono truncate max-w-[160px]">
              {status?.mode === 'hardware'
                ? status.port
                : status?.mode === 'simulation'
                ? 'ThreeBitFSM Reference Model'
                : 'No device attached'}
            </p>
          </div>
        </Card>

        <Card className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-emerald-950/60 border border-emerald-800/60 flex items-center justify-center shrink-0">
            <CheckCircle2 className="w-6 h-6 text-emerald-400" />
          </div>
          <div>
            <p className="text-xs font-medium text-slate-400">Completed Benchmarks</p>
            <h4 className="text-xl font-bold font-mono text-slate-100">
              {recentRuns.length} Runs
            </h4>
            <p className="text-[10px] text-emerald-400 font-mono">Saved in results/comparison</p>
          </div>
        </Card>

        <Card className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-amber-950/60 border border-amber-800/60 flex items-center justify-center shrink-0">
            <TrendingUp className="w-6 h-6 text-amber-400" />
          </div>
          <div>
            <p className="text-xs font-medium text-slate-400">Peak Model Accuracy</p>
            {peakStats ? (
              <>
                <h4 className="text-xl font-bold font-mono text-slate-100">
                  {peakStats.accuracy.toFixed(1)}%
                </h4>
                <p className="text-[10px] text-amber-400 font-mono truncate max-w-[160px]">
                  {peakStats.modelNames}
                </p>
              </>
            ) : (
              <>
                <h4 className="text-xl font-bold font-mono text-slate-400">--</h4>
                <p className="text-[10px] text-slate-500 font-mono">Run benchmark to compute</p>
              </>
            )}
          </div>
        </Card>
      </div>

      {/* Main Grid: Predictor Status & Virtual Hardware View */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left 2 Cols: Five Predictor Cards & Accuracy Chart */}
        <div className="lg:col-span-2 space-y-6">
          {/* Predictors Summary Cards */}
          <Card
            title="Five Branch Predictor Models"
            subtitle={
              latestDetail
                ? `Benchmark data from ${latestDetail.run_id} (${peakStats?.totalBranches || 0} branches evaluated per model)`
                : 'Models available in the BranchLab benchmark engine'
            }
            action={
              <Link
                to="/predictors"
                className="text-xs font-medium text-indigo-400 hover:text-indigo-300 flex items-center gap-1"
              >
                Architecture Specs <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            }
          >
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
              {ORDERED_PREDICTOR_KEYS.map((key) => {
                const info = getPredictorMeta(key);
                const stat = getPredictorStats(latestDetail?.overall, key);
                const acc = stat ? stat.accuracy_percent : null;
                const correct = stat ? stat.correct_predictions : null;
                const total = stat ? stat.total_branches : null;

                return (
                  <div
                    key={key}
                    className="p-3.5 rounded-lg bg-surface-elevated/70 border border-border-subtle hover:border-border-accent transition-all"
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <div className="flex items-center gap-2">
                          <span
                            className="w-2.5 h-2.5 rounded-full"
                            style={{ backgroundColor: info.color }}
                          />
                          <h4 className="text-sm font-semibold text-slate-200">{info.label}</h4>
                          {key === 'three_bit_fsm' ? (
                            <Badge variant="indigo" size="sm">
                              SW Ref Model / D12 (t2)
                            </Badge>
                          ) : (
                            <Badge variant="slate" size="sm">
                              SW / LED {info.pin}
                            </Badge>
                          )}
                        </div>
                        <p className="text-[11px] text-slate-400 mt-1 line-clamp-1">
                          {info.description}
                        </p>
                      </div>
                      <div className="text-right ml-2 shrink-0">
                        <span className="font-mono text-sm font-bold text-slate-100">
                          {acc !== null ? `${acc.toFixed(1)}%` : 'Unavailable'}
                        </span>
                        {correct !== null && total !== null ? (
                          <span className="block text-[10px] font-mono text-slate-500">
                            {correct}/{total}
                          </span>
                        ) : (
                          <span className="block text-[10px] font-mono text-slate-500">
                            No data
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Progress Bar */}
                    <div className="mt-3 w-full bg-slate-900 rounded-full h-1.5 overflow-hidden">
                      <div
                        className="h-full rounded-full transition-all duration-500"
                        style={{
                          width: `${acc !== null ? acc : 0}%`,
                          backgroundColor: acc !== null ? info.color : '#334155',
                        }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>

          {/* Comparative Accuracy Chart */}
          <Card
            title="Comparative Accuracy by Predictor"
            subtitle={
              latestDetail
                ? `Source: Run ${latestDetail.run_id} | Trace length ${latestDetail.metadata.length} | Software simulation verification`
                : 'Awaiting benchmark execution data from backend'
            }
            action={
              <Link
                to="/analytics"
                className="text-xs font-medium text-indigo-400 hover:text-indigo-300 flex items-center gap-1"
              >
                Full Analytics <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            }
          >
            {chartData.length === 0 ? (
              <div className="h-64 flex flex-col items-center justify-center text-slate-500 text-xs">
                <AlertCircle className="w-8 h-8 text-slate-600 mb-2" />
                <p>No benchmark run data loaded from backend.</p>
                <Link
                  to="/analytics"
                  className="mt-3 inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-indigo-600/30 text-indigo-300 border border-indigo-500/40 text-xs font-medium"
                >
                  <Play className="w-3 h-3" /> Run Benchmark Now
                </Link>
              </div>
            ) : (
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} margin={{ top: 15, right: 10, left: -20, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" vertical={false} />
                    <XAxis dataKey="name" stroke="#64748B" fontSize={11} tickLine={false} />
                    <YAxis stroke="#64748B" fontSize={11} domain={[0, 100]} tickLine={false} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#111827',
                        borderColor: '#2E3F5B',
                        borderRadius: '8px',
                        color: '#F8FAFC',
                        fontSize: '12px',
                      }}
                      formatter={(val: any) => [
                        val !== null && val !== undefined ? `${Number(val).toFixed(2)}%` : 'Unavailable',
                        'Accuracy',
                      ]}
                    />
                    <Bar dataKey="accuracy" radius={[4, 4, 0, 0]}>
                      {chartData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </Card>
        </div>

        {/* Right Col: Virtual Hardware Display & FSM State */}
        <div className="space-y-6">
          {/* Virtual Option A LED Array (D8–D12) */}
          <Card
            title="Option A Five-LED Display (D8–D12)"
            subtitle="D8: Perceptron | D9: Adaptive | D10: Hysteresis | D11: Meta-Perc | D12: Physical FSM"
            action={
              <Link
                to="/hardware"
                className="text-xs font-medium text-indigo-400 hover:text-indigo-300 flex items-center gap-1"
              >
                Hardware Hub <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            }
          >
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5">
              <LedIndicator
                pin="D8"
                name="Perceptron"
                isOn={latestStep !== null && latestStep.predictions !== undefined && latestStep.predictions.perceptron === 1}
                colorHex="#38BDF8"
                isHardware={false}
              />
              <LedIndicator
                pin="D9"
                name="Adaptive"
                isOn={latestStep !== null && latestStep.predictions !== undefined && latestStep.predictions.adaptive === 1}
                colorHex="#F59E0B"
                isHardware={false}
              />
              <LedIndicator
                pin="D10"
                name="Hysteresis"
                isOn={latestStep !== null && latestStep.predictions !== undefined && latestStep.predictions.hysteresis === 1}
                colorHex="#10B981"
                isHardware={false}
              />
              <LedIndicator
                pin="D11"
                name="Meta-Perc"
                isOn={latestStep !== null && latestStep.predictions !== undefined && latestStep.predictions.meta_perceptron === 1}
                colorHex="#E879F9"
                isHardware={false}
              />
              <LedIndicator
                pin="D12"
                name="Physical FSM"
                isOn={latestStep !== null && latestStep.predictions !== undefined && latestStep.predictions.fsm === 1}
                colorHex="#818CF8"
                isHardware={latestStep ? !latestStep.is_simulated : status?.mode === 'hardware'}
              />
            </div>
            <div className="mt-3 pt-2.5 border-t border-border-subtle flex flex-col sm:flex-row items-center justify-between text-[10px] font-mono text-slate-400 gap-1">
              <span className="text-slate-300 font-medium">LOGIC: LED ON = TAKEN (1) | LED OFF = NOT TAKEN (0)</span>
              <span className="text-slate-500">
                {latestStep !== null && latestStep.predictions !== undefined
                  ? `Live Telemetry: Branch #${latestStep.index + 1} of ${latestStep.total} (${latestStep.actual === 1 ? 'TAKEN' : 'NOT TAKEN'})`
                  : 'D8–D11 Software | D12 Physical FSM (t2)'}
              </span>
            </div>
          </Card>

          {/* FSM State Indicator */}
          <FsmStateNode
            currentBits={latestFsmBits}
            mode={
              latestStep
                ? (latestStep.is_simulated ? 'simulation' : 'hardware')
                : (status?.mode || 'disconnected')
            }
            isHardware={latestStep ? !latestStep.is_simulated : status?.mode === 'hardware'}
          />

          {/* Recent Activity Card */}
          <Card
            title="Recent Benchmark Runs"
            subtitle="Historical execution logs stored on host"
          >
            {isLoading ? (
              <p className="text-xs text-slate-500 py-3 text-center">Loading runs...</p>
            ) : recentRuns.length === 0 ? (
              <p className="text-xs text-slate-500 py-3 text-center">No runs recorded yet.</p>
            ) : (
              <div className="space-y-2">
                {recentRuns.slice(0, 3).map((run) => (
                  <div
                    key={run.run_id}
                    className="p-2.5 rounded-lg bg-surface-elevated/50 border border-border-subtle flex items-center justify-between text-xs"
                  >
                    <div>
                      <span className="font-mono text-slate-200 font-medium">{run.run_id}</span>
                      <div className="flex items-center gap-2 mt-0.5 text-[10px] text-slate-400">
                        <Clock className="w-3 h-3" />
                        <span>{run.created_at?.slice(0, 19).replace('T', ' ') || 'Archived'}</span>
                      </div>
                    </div>
                    <Link
                      to={`/analytics`}
                      className="px-2 py-1 rounded bg-surface hover:bg-surface-hover text-indigo-300 border border-border-subtle text-[11px] font-mono"
                    >
                      View
                    </Link>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
};
