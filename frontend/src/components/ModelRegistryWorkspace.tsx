import { useCallback, useEffect, useState } from 'react';
import { Activity, Cpu, PlayCircle, RotateCcw, ShieldCheck } from 'lucide-react';
import { apiFetch } from '../utils/api';

interface RegisteredModelItem {
  id: number;
  capability: string;
  name: string;
  version: number;
  version_label: string;
  algorithm: string;
  lifecycle_state: string;
  is_champion: boolean;
  artifact_sha256: string;
  test_metrics?: {
    brier_score?: number | null;
    roc_auc?: number | null;
    f1?: number | null;
    ece?: number | null;
    sample_count?: number;
  };
  baseline_metrics?: {
    constant_prevalence?: { brier_score?: number | null };
  };
  calibration_metrics?: {
    threshold_score?: number | null;
    calibration_false_positive_rate?: number | null;
    calibration_detection_recall?: number | null;
  };
  created_at: string;
}

interface SimulationItem {
  id: number;
  sequences_evaluated: number;
  baseline_total_attempts: number;
  adaptive_total_attempts: number;
  attempts_saved: number;
  savings_percent: number;
  failures_missed: number;
  missed_failure_rate: number;
  passed_acceptance: boolean;
}

export default function ModelRegistryWorkspace({ projectId }: { projectId: string }) {
  const [models, setModels] = useState<RegisteredModelItem[]>([]);
  const [simulations, setSimulations] = useState<SimulationItem[]>([]);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    try {
      const [mRes, pRes] = await Promise.all([
        apiFetch(`/api/project/${projectId}/ml/models/`),
        apiFetch(`/api/project/${projectId}/ml/policies/`),
      ]);
      if (mRes.ok) {
        const mData = await mRes.json();
        setModels(Array.isArray(mData) ? mData : []);
      }
      if (pRes.ok) {
        const pData = await pRes.json();
        setSimulations(Array.isArray(pData?.simulations) ? pData.simulations : []);
      }
    } catch {
      setError('Failed to fetch model registry state.');
    }
  }, [projectId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const trainModel = async (capability: 'Noir-Predict' | 'Noir-Detect') => {
    setBusy(true);
    setNotice(null);
    setError(null);
    try {
      const res = await apiFetch(`/api/project/${projectId}/ml/models/train/`, {
        method: 'POST',
        body: JSON.stringify({ capability }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data?.detail || `Training ${capability} failed.`);
      } else {
        const label = data?.model?.version_label || data?.version_label || capability;
        setNotice(`Trained local ${capability} artifact (${label}) on verified Noir Lab dataset.`);
        await loadData();
      }
    } catch {
      setError('Failed to trigger local model training.');
    } finally {
      setBusy(false);
    }
  };

  const transitionModel = async (id: number, toState: string) => {
    setBusy(true);
    setNotice(null);
    setError(null);
    try {
      const res = await apiFetch(`/api/project/${projectId}/ml/models/${id}/transition/`, {
        method: 'POST',
        body: JSON.stringify({ to_state: toState }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data?.detail || 'Transition rejected.');
      } else {
        setNotice(`Model ${data.version_label} -> ${data.lifecycle_state}`);
        await loadData();
      }
    } catch {
      setError('Model lifecycle transition error.');
    } finally {
      setBusy(false);
    }
  };

  const runOfflineSimulation = async () => {
    setBusy(true);
    setNotice(null);
    setError(null);
    try {
      const res = await apiFetch(`/api/project/${projectId}/ml/policies/simulate/`, {
        method: 'POST',
        body: JSON.stringify({ mode: 'STATISTICAL_ADAPTIVE' }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data?.detail || 'Offline simulation failed.');
      } else {
        setNotice(`Offline replay saved ${data.attempts_saved} attempts (${data.savings_percent}%) with ${data.failures_missed} missed failures.`);
        await loadData();
      }
    } catch {
      setError('Failed to run offline simulation.');
    } finally {
      setBusy(false);
    }
  };

  const activeChampion = models.find((m) => m.capability === 'Noir-Predict' && m.is_champion);

  return (
    <section className="bg-panel border border-line rounded-lg p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Cpu className="w-4 h-4 text-tone-violet" />
          <h2 className="text-sm font-semibold text-ink">Local ML Registry &amp; Adaptive Policy Control</h2>
          <span className="px-2 py-0.5 rounded text-[11px] font-mono bg-inset text-muted">
            {activeChampion ? `Active Champion: ${activeChampion.version_label}` : 'Deterministic Fallback (No Active Champion)'}
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={() => trainModel('Noir-Predict')}
            className="h-7 px-2.5 rounded bg-inset hover:bg-inset/80 border border-line text-xs text-ink inline-flex items-center gap-1 disabled:opacity-50"
          >
            <Activity className="w-3 h-3" /> Train Noir-Predict
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => trainModel('Noir-Detect')}
            className="h-7 px-2.5 rounded bg-inset hover:bg-inset/80 border border-line text-xs text-ink inline-flex items-center gap-1 disabled:opacity-50"
          >
            <ShieldCheck className="w-3 h-3" /> Train Noir-Detect
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={runOfflineSimulation}
            className="h-7 px-2.5 rounded bg-inset hover:bg-inset/80 border border-line text-xs text-ink inline-flex items-center gap-1 disabled:opacity-50"
          >
            <PlayCircle className="w-3 h-3" /> Simulate Policy
          </button>
        </div>
      </div>

      {notice && (
        <div className="text-xs font-mono text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 rounded px-3 py-1.5">
          {notice}
        </div>
      )}
      {error && (
        <div className="text-xs font-mono text-rose-400 bg-rose-500/10 border border-rose-500/20 rounded px-3 py-1.5">
          {error}
        </div>
      )}

      {models.length === 0 ? (
        <div className="text-xs text-muted font-mono bg-inset/60 rounded p-3">
          No locally trained ML models are registered yet. Safety gates and test execution rely strictly on deterministic Phase 7/8 rules.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-line text-muted font-mono">
                <th className="py-1.5 pr-3">Model</th>
                <th className="py-1.5 pr-3">Capability</th>
                <th className="py-1.5 pr-3">State</th>
                <th className="py-1.5 pr-3">Held-Out Test Metrics</th>
                <th className="py-1.5">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line/60 font-mono">
              {models.map((m) => (
                <tr key={m.id}>
                  <td className="py-1.5 pr-3 text-ink">
                    {m.version_label}
                    {m.is_champion && (
                      <span className="ml-1.5 px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-400 text-[10px]">
                        CHAMPION
                      </span>
                    )}
                  </td>
                  <td className="py-1.5 pr-3 text-secondary">{m.capability}</td>
                  <td className="py-1.5 pr-3">{m.lifecycle_state}</td>
                  <td className="py-1.5 pr-3 text-secondary">
                    {m.capability === 'Noir-Predict' ? (
                      <>
                        brier={m.test_metrics?.brier_score ?? 'N/A'} · auc={m.test_metrics?.roc_auc ?? 'N/A'} · base_brier=
                        {m.baseline_metrics?.constant_prevalence?.brier_score ?? 'N/A'}
                      </>
                    ) : (
                      <>
                        thr={m.calibration_metrics?.threshold_score ?? 'N/A'} · fp_rate=
                        {m.calibration_metrics?.calibration_false_positive_rate ?? 'N/A'}
                      </>
                    )}
                  </td>
                  <td className="py-1.5 space-x-1">
                    {m.lifecycle_state === 'VALIDATED' && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => transitionModel(m.id, 'APPROVED')}
                        className="px-2 py-0.5 rounded bg-inset border border-line hover:text-ink text-secondary"
                      >
                        Approve
                      </button>
                    )}
                    {m.lifecycle_state === 'APPROVED' && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => transitionModel(m.id, 'SHADOW_DEPLOYED')}
                        className="px-2 py-0.5 rounded bg-inset border border-line hover:text-ink text-secondary"
                      >
                        Shadow
                      </button>
                    )}
                    {(m.lifecycle_state === 'APPROVED' || m.lifecycle_state === 'SHADOW_DEPLOYED' || m.lifecycle_state === 'DEPRECATED') && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => transitionModel(m.id, 'ACTIVE')}
                        className="px-2 py-0.5 rounded bg-inset border border-line hover:text-emerald-400 text-secondary"
                      >
                        {m.lifecycle_state === 'DEPRECATED' ? (
                          <span className="inline-flex items-center gap-0.5"><RotateCcw className="w-2.5 h-2.5" /> Restore</span>
                        ) : (
                          'Promote'
                        )}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {simulations.length > 0 && (
        <div className="pt-2 border-t border-line/60 text-xs font-mono text-secondary">
          Latest Offline Policy Replay: evaluated {simulations[0].sequences_evaluated} sequences · baseline{' '}
          {simulations[0].baseline_total_attempts} vs adaptive {simulations[0].adaptive_total_attempts} attempts (
          {simulations[0].savings_percent}% saved, {simulations[0].failures_missed} missed failures).
        </div>
      )}
    </section>
  );
}
