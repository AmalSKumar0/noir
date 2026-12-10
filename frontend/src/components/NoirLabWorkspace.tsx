import { useCallback, useEffect, useState } from 'react';
import { Beaker, CheckCircle2, Database, Play, RefreshCw, ShieldAlert } from 'lucide-react';
import { apiFetch } from '../utils/api';

interface LabScenario {
  scenario_id: string;
  version: string;
  category: string;
  fault_type: string;
  target_component: string;
  expected_behavior: string;
}

interface LabVariant {
  id: string;
  is_defective: boolean;
  known_defect_category?: string;
}

interface LabDataset {
  id: number;
  name: string;
  version: number;
  environment: string;
  record_count: number;
  leakage_check_passed: boolean;
  checksum_sha256: string;
  partitions: Record<string, number>;
  quality_report: {
    passed_assertions?: number;
    failed_assertions?: number;
    censored_next_attempt_labels?: number;
    uncensored_next_attempt_labels?: number;
    next_attempt_failure_prevalence?: number | null;
    recommendations?: string[];
  };
  created_at: string;
}

export default function NoirLabWorkspace({ projectId }: { projectId: string }) {
  const [variants, setVariants] = useState<LabVariant[]>([]);
  const [scenarios, setScenarios] = useState<LabScenario[]>([]);
  const [datasets, setDatasets] = useState<LabDataset[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadLab = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [scRes, dsRes] = await Promise.all([
        apiFetch(`/api/project/${projectId}/lab/scenarios/`),
        apiFetch(`/api/project/${projectId}/lab/datasets/`),
      ]);
      if (scRes.ok) {
        const scData = await scRes.json();
        setVariants(Array.isArray(scData?.variants) ? scData.variants : []);
        setScenarios(Array.isArray(scData?.scenarios) ? scData.scenarios : []);
      }
      if (dsRes.ok) {
        const dsData = await dsRes.json();
        setDatasets(Array.isArray(dsData) ? dsData : []);
      }
    } catch {
      setError('Failed to load Noir Lab metadata.');
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    loadLab();
  }, [loadLab]);

  const runSmokeCampaign = async () => {
    setBusy(true);
    setMessage(null);
    setError(null);
    try {
      const res = await apiFetch(`/api/project/${projectId}/lab/campaigns/`, {
        method: 'POST',
        body: JSON.stringify({ profile: 'smoke', environment: 'lab-local' }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data?.detail || 'Noir Lab campaign execution failed.');
      } else {
        setMessage(`Executed ${data.runs_executed} isolated lab runs (${data.passed_runs} passed, ${data.failed_runs} failed).`);
        await loadLab();
      }
    } catch {
      setError('Failed to run Noir Lab campaign.');
    } finally {
      setBusy(false);
    }
  };

  const buildDataset = async () => {
    setBusy(true);
    setMessage(null);
    setError(null);
    try {
      const res = await apiFetch(`/api/project/${projectId}/lab/datasets/`, {
        method: 'POST',
        body: JSON.stringify({ name: 'noir-lab-dataset', environment: 'lab-local' }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data?.detail || 'Dataset build failed.');
      } else {
        setMessage(`Built dataset ${data.name}-v${data.version} (${data.record_count} records, leakage_ok=${String(data.leakage_check_passed)}).`);
        await loadLab();
      }
    } catch {
      setError('Failed to build dataset.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="bg-panel border border-line rounded-lg p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Beaker className="w-4 h-4 text-tone-violet" />
          <h2 className="text-sm font-semibold text-ink">Noir Lab &amp; Training Dataset Registry</h2>
          <span className="px-2 py-0.5 rounded text-[11px] font-mono bg-inset text-muted">
            {variants.length} variants · {scenarios.length} scenarios
          </span>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={runSmokeCampaign}
            className="h-7 px-2.5 rounded bg-inset hover:bg-inset/80 border border-line text-xs text-ink inline-flex items-center gap-1 disabled:opacity-50"
          >
            <Play className="w-3 h-3" />
            Run Smoke Matrix
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={buildDataset}
            className="h-7 px-2.5 rounded bg-inset hover:bg-inset/80 border border-line text-xs text-ink inline-flex items-center gap-1 disabled:opacity-50"
          >
            <Database className="w-3 h-3" />
            Build Dataset
          </button>
          <button
            type="button"
            onClick={loadLab}
            className="h-7 px-2 rounded bg-inset hover:bg-inset/80 border border-line text-xs text-secondary inline-flex items-center"
            title="Refresh"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {message && (
        <div className="text-xs font-mono text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 rounded px-3 py-1.5">
          {message}
        </div>
      )}
      {error && (
        <div className="text-xs font-mono text-rose-400 bg-rose-500/10 border border-rose-500/20 rounded px-3 py-1.5">
          {error}
        </div>
      )}

      {datasets.length === 0 ? (
        <div className="text-xs text-muted font-mono bg-inset/60 rounded p-3">
          No Noir Lab datasets recorded yet. Run an isolated Smoke/Development matrix and build a leakage-checked dataset before training local ML models.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-line text-muted font-mono">
                <th className="py-1.5 pr-3">Dataset</th>
                <th className="py-1.5 pr-3">Records</th>
                <th className="py-1.5 pr-3">Pass / Fail</th>
                <th className="py-1.5 pr-3">Censored</th>
                <th className="py-1.5 pr-3">Partitions (Tr/Val/Cal/Te/Unseen)</th>
                <th className="py-1.5">Leakage Check</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line/60 font-mono">
              {datasets.map((ds) => {
                const p = ds.partitions || {};
                const q = ds.quality_report || {};
                return (
                  <tr key={ds.id}>
                    <td className="py-1.5 pr-3 text-ink">{ds.name}-v{ds.version}</td>
                    <td className="py-1.5 pr-3">{ds.record_count}</td>
                    <td className="py-1.5 pr-3">
                      {q.passed_assertions ?? 0} / {q.failed_assertions ?? 0}
                    </td>
                    <td className="py-1.5 pr-3">{q.censored_next_attempt_labels ?? 0}</td>
                    <td className="py-1.5 pr-3 text-secondary">
                      {p.train ?? 0}/{p.validation ?? 0}/{p.calibration ?? 0}/{p.test ?? 0}/{p.unseen_variant ?? 0}
                    </td>
                    <td className="py-1.5">
                      {ds.leakage_check_passed ? (
                        <span className="inline-flex items-center gap-1 text-emerald-400">
                          <CheckCircle2 className="w-3 h-3" /> clean
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-rose-400">
                          <ShieldAlert className="w-3 h-3" /> violation
                        </span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
