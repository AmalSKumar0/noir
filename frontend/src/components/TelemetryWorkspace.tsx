import { useCallback, useEffect, useState } from 'react';
import { Activity, AlertCircle, Database, Download, RefreshCw } from 'lucide-react';
import { apiFetch } from '../utils/api';

interface CollectorInfo {
  collector_id: string;
  source_identity: string;
  availability_status: string;
  supported_measurements: string[];
  required_permissions: string[];
  collection_errors: string[];
}

interface TelemetrySummaryItem {
  id: number;
  run_id: number;
  campaign_id: number | null;
  test_id: string;
  environment: string;
  duration_ms: number | null;
  assertion_outcome: string;
  timeout_occurred: boolean;
  cleanup_status: string;
  unavailable_sources: string[];
  http_metrics: {
    request_count?: number | null;
    error_rate_percent?: number | null;
    throughput_rps?: number | null;
    timeout_count?: number | null;
    response_latency_ms?: {
      mean?: number | null;
      p95?: number | null;
      p99?: number | null;
      p95_status?: string;
      p99_status?: string;
    };
  };
  system_metrics: {
    runner?: { cpu_percent?: number | null; memory_mb?: number | null; available_memory_mb?: number | null };
    target?: { cpu_percent?: number | null; memory_mb?: number | null };
  };
  fault_telemetry: {
    fault_type?: string;
    target?: string;
    recovery_duration_s?: number | null;
    activation_confirmed?: boolean;
  };
  quality_summary: {
    total_observations?: number;
    unavailable_sources_count?: number;
  };
  created_at: string;
}

interface QualityPayload {
  observation_quality_counts: Record<string, number>;
  total_observations: number;
  incomplete_windows_count: number;
  collectors: CollectorInfo[];
  summaries: TelemetrySummaryItem[];
}

interface BaselineComparisonItem {
  id: number;
  summary_id: number;
  baseline_name: string;
  baseline_version: number;
  compatible_context: boolean;
  incompatibility_reasons: string[];
  deltas: {
    absolute_latency_change_ms?: number | null;
    percentage_latency_change?: { display?: string };
    error_rate_change_percent?: number | null;
    memory_growth_mb?: number | null;
    recovery_duration_s?: number | null;
  };
}

interface RunDetailPayload {
  summary: TelemetrySummaryItem;
  windows: {
    id: number;
    window_name: string;
    sample_count: number;
    completeness: string;
    started_at: string | null;
    ended_at: string | null;
  }[];
  logs: {
    id: number;
    timestamp: string;
    severity: string;
    component: string;
    message: string;
    trace_id: string;
  }[];
}

interface ExportManifest {
  dataset_uid: string;
  export_format: string;
  record_count: number;
  digest_sha256: string;
  created_at?: string;
}

const btnCls = 'inline-flex items-center gap-1.5 rounded border border-line px-2.5 py-1.5 text-xs font-medium text-ink hover:bg-inset disabled:opacity-50 cursor-pointer';

function fmtVal(val: number | null | undefined, suffix = ''): string {
  if (val === null || val === undefined) return 'Unavailable';
  return `${val}${suffix}`;
}

export default function TelemetryWorkspace({ projectId }: { projectId: string | number }) {
  const base = `/api/project/${projectId}/telemetry/`;
  const [quality, setQuality] = useState<QualityPayload | null>(null);
  const [comparisons, setComparisons] = useState<BaselineComparisonItem[]>([]);
  const [exportsList, setExportsList] = useState<ExportManifest[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<number | null>(null);
  const [runDetail, setRunDetail] = useState<RunDetailPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const loadOverview = useCallback(async () => {
    setError('');
    try {
      const [qRes, bRes, eRes] = await Promise.all([
        apiFetch(base + 'quality/'),
        apiFetch(base + 'baselines/'),
        apiFetch(base + 'datasets/export/'),
      ]);
      if (qRes.ok) {
        const qData: QualityPayload = await qRes.json();
        setQuality(qData);
        if (qData.summaries.length > 0 && !selectedRunId) {
          setSelectedRunId(qData.summaries[0].run_id);
        }
      }
      if (bRes.ok) {
        const bData = await bRes.json();
        setComparisons(bData.comparisons || []);
      }
      if (eRes.ok) {
        setExportsList(await eRes.json());
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load telemetry overview.');
    } finally {
      setLoading(false);
    }
  }, [base, selectedRunId]);

  const loadRunDetail = useCallback(async (rid: number) => {
    try {
      const res = await apiFetch(`${base}runs/${rid}/`);
      if (res.ok) {
        setRunDetail(await res.json());
      }
    } catch {
      // ignore transient run detail errors
    }
  }, [base]);

  useEffect(() => {
    loadOverview();
    const reload = () => loadOverview();
    window.addEventListener('noir_run_completed', reload);
    return () => window.removeEventListener('noir_run_completed', reload);
  }, [loadOverview]);

  useEffect(() => {
    if (selectedRunId) loadRunDetail(selectedRunId);
  }, [selectedRunId, loadRunDetail]);

  async function triggerExport(format: 'jsonl' | 'csv') {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const res = await apiFetch(base + 'datasets/export/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ export_format: format }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'Export failed.');
      setNotice(`Generated ${format.toUpperCase()} dataset (${data.manifest.record_count} record(s), sha256 ${data.manifest.digest_sha256.slice(0, 12)}).`);
      await loadOverview();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not export dataset.');
    } finally {
      setBusy(false);
    }
  }

  const summaries = quality?.summaries || [];
  const activeSummary = runDetail?.summary || summaries.find(s => s.run_id === selectedRunId) || null;

  return (
    <section className="space-y-4 rounded-lg border border-line bg-panel p-4 text-xs text-secondary">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-ink flex items-center gap-2">
            <Activity className="h-4 w-4 text-tone-cyan" />
            Structured Telemetry & Observability
          </h3>
          <p className="text-muted mt-0.5">
            Measured observations, window timelines, baseline deltas, and explicit unavailable sources (no fabricated values or ML predictions).
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" disabled={busy} className={btnCls} onClick={() => triggerExport('jsonl')}>
            <Download className="h-3.5 w-3.5" /> Export JSONL
          </button>
          <button type="button" disabled={busy} className={btnCls} onClick={() => triggerExport('csv')}>
            <Download className="h-3.5 w-3.5" /> Export CSV
          </button>
          <button type="button" className={btnCls} onClick={() => { loadOverview(); if (selectedRunId) loadRunDetail(selectedRunId); }}>
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </button>
        </div>
      </div>

      {error && <p role="alert" className="text-tone-rose">{error}</p>}
      {notice && <p role="status" className="text-tone-emerald">{notice}</p>}

      {loading ? <p>Loading telemetry…</p> : quality && (
        <>
          {/* Data Quality Overview */}
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
            <div className="rounded border border-line bg-canvas p-2.5">
              <div className="text-[10px] uppercase text-muted">Total observations</div>
              <div className="font-mono text-sm font-semibold text-ink">{quality.total_observations}</div>
            </div>
            <div className="rounded border border-line bg-canvas p-2.5">
              <div className="text-[10px] uppercase text-muted">Measured</div>
              <div className="font-mono text-sm font-semibold text-tone-emerald">{quality.observation_quality_counts.MEASURED || 0}</div>
            </div>
            <div className="rounded border border-line bg-canvas p-2.5">
              <div className="text-[10px] uppercase text-muted">Unavailable</div>
              <div className="font-mono text-sm font-semibold text-tone-amber">{quality.observation_quality_counts.UNAVAILABLE || 0}</div>
            </div>
            <div className="rounded border border-line bg-canvas p-2.5">
              <div className="text-[10px] uppercase text-muted">Invalid / Failed</div>
              <div className="font-mono text-sm font-semibold text-tone-rose">
                {(quality.observation_quality_counts.INVALID || 0) + (quality.observation_quality_counts.COLLECTION_FAILED || 0)}
              </div>
            </div>
            <div className="rounded border border-line bg-canvas p-2.5">
              <div className="text-[10px] uppercase text-muted">Incomplete windows</div>
              <div className="font-mono text-sm font-semibold text-ink">{quality.incomplete_windows_count}</div>
            </div>
          </div>

          {/* Run Selector & Run Telemetry */}
          {summaries.length > 0 ? (
            <div className="space-y-3 rounded border border-line bg-canvas p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <strong className="text-ink">Run Telemetry</strong>
                <select
                  className="rounded border border-line bg-panel px-2 py-1 font-mono text-xs text-ink"
                  value={selectedRunId || ''}
                  onChange={e => setSelectedRunId(Number(e.target.value))}
                >
                  {summaries.map(s => (
                    <option key={s.run_id} value={s.run_id}>
                      Run #{s.run_id} · {s.test_id} ({s.assertion_outcome})
                    </option>
                  ))}
                </select>
              </div>

              {activeSummary && (
                <div className="space-y-2">
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                    <div className="rounded border border-line bg-panel p-2">
                      <div className="text-[10px] text-muted uppercase">Execution Duration</div>
                      <div className="font-mono text-ink">{fmtVal(activeSummary.duration_ms, ' ms')}</div>
                    </div>
                    <div className="rounded border border-line bg-panel p-2">
                      <div className="text-[10px] text-muted uppercase">Mean / P95 Latency</div>
                      <div className="font-mono text-ink">
                        {fmtVal(activeSummary.http_metrics?.response_latency_ms?.mean, ' ms')} / {fmtVal(activeSummary.http_metrics?.response_latency_ms?.p95, ' ms')}
                      </div>
                    </div>
                    <div className="rounded border border-line bg-panel p-2">
                      <div className="text-[10px] text-muted uppercase">Error Rate / Timeouts</div>
                      <div className="font-mono text-ink">
                        {fmtVal(activeSummary.http_metrics?.error_rate_percent, '%')} / {fmtVal(activeSummary.http_metrics?.timeout_count)}
                      </div>
                    </div>
                    <div className="rounded border border-line bg-panel p-2">
                      <div className="text-[10px] text-muted uppercase">Runner vs Target Mem</div>
                      <div className="font-mono text-ink">
                        {fmtVal(activeSummary.system_metrics?.runner?.memory_mb, ' MB')} / {fmtVal(activeSummary.system_metrics?.target?.memory_mb, ' MB')}
                      </div>
                    </div>
                  </div>

                  {activeSummary.unavailable_sources?.length > 0 && (
                    <div className="flex items-center gap-1.5 text-[11px] text-tone-amber">
                      <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                      <span>Unavailable telemetry sources: {activeSummary.unavailable_sources.join(', ')}</span>
                    </div>
                  )}

                  {runDetail?.windows && runDetail.windows.length > 0 && (
                    <div>
                      <strong className="text-ink block mb-1">Observation Windows</strong>
                      <div className="grid gap-1.5 sm:grid-cols-3">
                        {runDetail.windows.map(w => (
                          <div key={w.id} className="rounded border border-line bg-panel p-2 font-mono text-[11px]">
                            <div className="text-ink font-semibold">{w.window_name}</div>
                            <div className="text-muted">samples={w.sample_count} · {w.completeness}</div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {runDetail?.logs && runDetail.logs.length > 0 && (
                    <details className="rounded border border-line bg-panel p-2">
                      <summary className="cursor-pointer font-medium text-ink">Correlated Structured Logs ({runDetail.logs.length})</summary>
                      <div className="mt-2 max-h-40 overflow-y-auto space-y-1 font-mono text-[11px]">
                        {runDetail.logs.map(l => (
                          <div key={l.id}>
                            <span className="text-ink">[{l.severity}]</span> {l.component}: {l.message}
                            {l.trace_id && <span className="text-muted"> (trace={l.trace_id})</span>}
                          </div>
                        ))}
                      </div>
                    </details>
                  )}
                </div>
              )}
            </div>
          ) : (
            <p className="text-muted">No execution telemetry summaries recorded yet.</p>
          )}

          {/* Baseline Comparisons */}
          {comparisons.length > 0 && (
            <div className="space-y-1.5 rounded border border-line bg-canvas p-3">
              <strong className="text-ink">Baseline Comparisons</strong>
              {comparisons.slice(0, 5).map(cmp => (
                <div key={cmp.id} className="rounded border border-line bg-panel p-2 flex flex-wrap justify-between gap-2">
                  <span>
                    <strong className="text-ink">{cmp.baseline_name} v{cmp.baseline_version}</strong>
                    {!cmp.compatible_context && <span className="ml-2 text-tone-amber">(Incompatible: {cmp.incompatibility_reasons.join('; ')})</span>}
                  </span>
                  <span className="font-mono">
                    Latency Δ: {fmtVal(cmp.deltas.absolute_latency_change_ms, ' ms')} ({cmp.deltas.percentage_latency_change?.display || 'N/A'})
                  </span>
                </div>
              ))}
            </div>
          )}

          {/* Collectors & Dataset Exports */}
          <div className="grid gap-3 md:grid-cols-2">
            <details className="rounded border border-line bg-canvas p-3">
              <summary className="cursor-pointer font-semibold text-ink">Registered Telemetry Collectors ({quality.collectors.length})</summary>
              <div className="mt-2 space-y-1.5">
                {quality.collectors.map(c => (
                  <div key={c.collector_id} className="rounded border border-line bg-panel p-2">
                    <div className="flex justify-between font-mono text-[11px]">
                      <span className="text-ink font-semibold">{c.collector_id}</span>
                      <span className={c.availability_status === 'AVAILABLE' ? 'text-tone-emerald' : 'text-tone-amber'}>
                        {c.availability_status}
                      </span>
                    </div>
                    {c.collection_errors?.length > 0 && <p className="text-[11px] text-muted mt-0.5">{c.collection_errors.join(' ')}</p>}
                  </div>
                ))}
              </div>
            </details>

            <details className="rounded border border-line bg-canvas p-3">
              <summary className="cursor-pointer font-semibold text-ink flex items-center gap-1.5">
                <Database className="h-3.5 w-3.5 text-tone-violet" /> Reproducible Dataset Exports ({exportsList.length})
              </summary>
              <div className="mt-2 space-y-1.5 font-mono text-[11px]">
                {exportsList.length === 0 ? <p className="text-muted">No exports generated yet.</p> : exportsList.slice(0, 10).map(exp => (
                  <div key={exp.dataset_uid} className="rounded border border-line bg-panel p-2">
                    <div className="text-ink">{exp.export_format.toUpperCase()} · {exp.record_count} record(s)</div>
                    <div className="text-muted truncate">sha256: {exp.digest_sha256}</div>
                  </div>
                ))}
              </div>
            </details>
          </div>
        </>
      )}
    </section>
  );
}
