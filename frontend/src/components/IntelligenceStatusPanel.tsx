import { useEffect, useState } from 'react';
import { ShieldCheck, Cpu, AlertCircle } from 'lucide-react';
import { apiFetch } from '../utils/api';

interface DecisionSummary {
  id: number;
  run_id: number;
  engine_mode: string;
  decision: string;
  decision_reason: string;
  triggered_policy: string;
  policy_rule_id: string;
  execution_outcome: string;
  attempt_number: number;
  max_attempts: number;
  remaining_budget: number;
  safety_status: string;
  model_available: boolean;
  model_version: string | null;
  validation_status: string;
  explanation?: {
    what_was_tested?: string;
    what_was_observed?: string;
    supporting_run_ids?: number[];
    evidence_references?: string[];
  };
  created_at: string | null;
}

interface IntelligenceStatus {
  schema_version: string;
  engine_mode: string;
  ml_model_available: boolean;
  external_ai_required: boolean;
  recorded_decisions_count: number;
  latest_decision: DecisionSummary | null;
  capabilities: Record<string, {
    capability: string;
    available: boolean;
    validation_status: string;
    reason: string;
  }>;
}

export default function IntelligenceStatusPanel({ projectId }: { projectId: string | number }) {
  const [status, setStatus] = useState<IntelligenceStatus | null>(null);
  const [error, setError] = useState('');
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    const reload = () => setRefresh(n => n + 1);
    window.addEventListener('noir_run_completed', reload);
    return () => window.removeEventListener('noir_run_completed', reload);
  }, []);

  useEffect(() => {
    let active = true;
    setError('');
    apiFetch(`/api/project/${projectId}/intelligence/status/`)
      .then(async res => {
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.detail || 'Could not load local engine status.');
        if (active) setStatus(data);
      })
      .catch(err => {
        if (active) setError(err instanceof Error ? err.message : 'Could not load engine status.');
      });
    return () => { active = false; };
  }, [projectId, refresh]);

  const latest = status?.latest_decision;

  return (
    <section className="space-y-3 rounded-lg border border-line bg-panel p-4 text-xs text-secondary">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-tone-emerald" />
          <h3 className="text-sm font-semibold text-ink">Noir Local Intelligence Engine</h3>
        </div>
        <span className="rounded border border-line bg-inset px-2 py-0.5 font-mono text-[11px] text-ink">
          {status?.engine_mode || 'deterministic_local_policy'}
        </span>
      </div>

      {error && <p role="alert" className="text-tone-rose">{error}</p>}

      {status && (
        <>
          <div className="grid gap-2 sm:grid-cols-3">
            <div className="rounded border border-line bg-canvas p-2.5">
              <div className="text-[10px] uppercase text-muted">Local engine status</div>
              <div className="mt-1 font-semibold text-tone-emerald">Active · Deterministic Policies</div>
              <div className="mt-0.5 text-[11px] text-muted">External AI required: {status.external_ai_required ? 'Yes' : 'No'}</div>
            </div>
            <div className="rounded border border-line bg-canvas p-2.5">
              <div className="text-[10px] uppercase text-muted">Trained ML model</div>
              <div className="mt-1 flex items-center gap-1.5 font-semibold text-tone-amber">
                <Cpu className="h-3.5 w-3.5" />
                <span>{status.ml_model_available ? 'Available' : 'Not yet available'}</span>
              </div>
              <div className="mt-0.5 text-[11px] text-muted">
                {status.ml_model_available
                  ? 'Validated local model active'
                  : 'Deterministic rules govern execution until trained models exist'}
              </div>
            </div>
            <div className="rounded border border-line bg-canvas p-2.5">
              <div className="text-[10px] uppercase text-muted">Recorded policy decisions</div>
              <div className="mt-1 font-mono text-sm font-semibold text-ink">{status.recorded_decisions_count}</div>
              <div className="mt-0.5 text-[11px] text-muted">Contract schema v{status.schema_version}</div>
            </div>
          </div>

          {latest ? (
            <div className="space-y-1.5 rounded border border-line bg-inset p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <strong className="text-ink">Latest controller decision · {latest.decision}</strong>
                <span className="font-mono text-[11px] text-muted">
                  Attempt {latest.attempt_number} / {latest.max_attempts} · Outcome: {latest.execution_outcome}
                </span>
              </div>
              <p><strong className="text-ink">Decision reason:</strong> {latest.decision_reason}</p>
              <p><strong className="text-ink">Policy rule:</strong> {latest.triggered_policy} ({latest.policy_rule_id})</p>
              {latest.explanation?.supporting_run_ids && latest.explanation.supporting_run_ids.length > 0 && (
                <p>
                  <strong className="text-ink">Supporting evidence:</strong>{' '}
                  Runs {latest.explanation.supporting_run_ids.map(id => `#${id}`).join(', ')}
                  {latest.explanation.evidence_references?.length
                    ? ` (${latest.explanation.evidence_references.join(', ')})`
                    : ''}
                </p>
              )}
            </div>
          ) : (
            <div className="flex items-center gap-2 rounded border border-line bg-inset p-2.5 text-muted">
              <AlertCircle className="h-3.5 w-3.5 shrink-0" />
              <span>No deterministic loop decisions recorded yet. Run <code>noir regression --adaptive 5 ...</code> to evaluate an approved test.</span>
            </div>
          )}
        </>
      )}
    </section>
  );
}
