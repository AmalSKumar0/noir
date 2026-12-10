import { useEffect, useState } from 'react';
import { apiFetch } from '../utils/api';

interface Artifact { source: string; digest: string; revision: number }

interface DecisionExplanation {
  what_was_tested?: string;
  what_was_observed?: string;
  decision?: string;
  decision_reason?: string;
  triggered_policy?: string;
  attempts_executed?: number;
  attempts_remaining?: number;
  supporting_run_ids?: number[];
  evidence_references?: string[];
  observed_facts?: string[];
  suspected_causes?: string[];
  uncertainties?: string[];
  next_check?: string;
}

interface DecisionRecord {
  id: number;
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
  explanation?: DecisionExplanation;
}

interface LegacyInsight {
  decision: string;
  observation: string;
  possible_cause: string;
  uncertainty: string;
  next_check: string;
  run_ids: number[];
}

interface Run {
  id: number;
  revision: number;
  commit: string;
  dirty: boolean;
  status: string;
  output: string;
  attempt: number;
  decision_record?: DecisionRecord | null;
  insight?: LegacyInsight | null;
}

interface EngineStatus {
  engine_mode: string;
  ml_model_available: boolean;
  external_ai_required: boolean;
  max_approved_budget: number;
}

const input = 'block w-full rounded border border-line bg-panel px-2 py-1.5 text-ink';
const button = 'rounded border border-line px-2.5 py-1.5 font-medium text-accent hover:bg-panel disabled:opacity-50';

export default function RegressionPilot({ url, index, revision, sourceId, requirement, unsaved }: {
  url: string; index: number; revision: number; sourceId: number; requirement: boolean; unsaved: boolean;
}) {
  const endpoint = `${url}${index}/pilot/`;
  const [fixture, setFixture] = useState('noir_observation');
  const [field, setField] = useState('');
  const [expected, setExpected] = useState('');
  const [preview, setPreview] = useState<Artifact | null>(null);
  const [approval, setApproval] = useState<Artifact | null>(null);
  const [history, setHistory] = useState<Run[]>([]);
  const [engineStatus, setEngineStatus] = useState<EngineStatus | null>(null);
  const [reload, setReload] = useState(0);
  const [busy, setBusy] = useState(false);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setReady(false);
    setError('');
    apiFetch(endpoint + '?revision=' + revision).then(async response => {
      if (!response.ok) throw new Error('Could not load approved tests.');
      const data = await response.json();
      if (active) {
        setApproval(data.approval);
        setHistory(data.history || []);
        setEngineStatus(data.engine_status || null);
        setReady(true);
      }
    }).catch(e => { if (active) setError(String(e.message)); });
    return () => { active = false; };
  }, [endpoint, revision, reload]);

  async function render(intent: 'preview' | 'approve') {
    setBusy(true);
    setError('');
    try {
      let value;
      try { value = JSON.parse(expected); } catch { throw new Error('Enter a JSON string in double quotes, a number, or a boolean.'); }
      const response = await apiFetch(endpoint, { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ intent, fixture, field, expected: value, revision, digest: preview?.digest }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || Object.entries(data).map(([k, v]) => k + ': ' + v).join(' '));
      if (intent === 'approve') setApproval(data);
      setPreview(data);
    } catch (e) { setError(e instanceof Error ? e.message : 'Could not render test.'); }
    finally { setBusy(false); }
  }

  const artifact = approval || preview;
  const filename = artifact?.source.match(/^def (test_\w+)\(/)?.[1] + '.py';
  function download() {
    if (!approval) return;
    const href = URL.createObjectURL(new Blob([approval.source], { type: 'text/x-python' }));
    const link = document.createElement('a');
    link.href = href; link.download = filename; link.click();
    setTimeout(() => URL.revokeObjectURL(href), 1000);
  }

  return <section className="space-y-2 rounded border border-line p-3">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h4 className="font-semibold text-ink">Executable pytest test · draft revision {revision}</h4>
      <span className="rounded border border-line bg-inset px-2 py-0.5 font-mono text-[11px] text-secondary">
        {engineStatus?.engine_mode || 'deterministic_local_policy'} · ML model: {engineStatus?.ml_model_available ? 'available' : 'unavailable'}
      </span>
    </div>
    <p className="text-xs text-muted">
      Local execution controller uses deterministic safety and budget policies (trained ML model is not yet available).
    </p>
    {ready && !approval && <fieldset className="space-y-2" disabled={busy || unsaved}>
      <p>Choose a project fixture that performs the draft’s setup and action and returns a dictionary of observations.</p>
      <label className="block">Fixture name<input className={input} value={fixture} onChange={e => { setFixture(e.target.value); setPreview(null); }} /></label>
      <label className="block">Observed field<input className={input} value={field} onChange={e => { setField(e.target.value); setPreview(null); }} /></label>
      <label className="block">Expected JSON value<input className={input} placeholder={'"fallback"'} value={expected} onChange={e => { setExpected(e.target.value); setPreview(null); }} /></label>
      <button type="button" className={button} disabled={!field || !expected || !fixture} onClick={() => render('preview')}>Preview test</button>
    </fieldset>}
    {unsaved && <p>Save your edits to approve a test for the new revision.</p>}
    {artifact && <pre className="overflow-x-auto rounded bg-panel p-2 text-xs">{artifact.source}</pre>}
    {preview && !approval && <button type="button" className={button} disabled={busy || unsaved} onClick={() => render('approve')}>Approve this test</button>}
    {approval && <>
      <button type="button" className={button} onClick={download}>Download approved test</button>
      <p>Place the file alongside the project’s pytest tests. Run this from the connected workspace with the Noir CLI on each revision.</p>
      <code className="block break-all">noir regression {requirement && '--requirement '}{sourceId} {index} {approval.revision} tests/{filename}</code>
      <p>Run with deterministic local policy control after each attempt. Stops on assertion failure, execution/fixture error, cancellation, safety restriction, or the approved attempt budget (max {engineStatus?.max_approved_budget ?? 20}).</p>
      <code className="block break-all">noir regression --adaptive 5 {requirement && '--requirement '}{sourceId} {index} {approval.revision} tests/{filename}</code>
      <p className="text-xs text-muted">Legacy flag <code>--ai-loop 5</code> remains supported as a compatibility alias.</p>
    </>}
    {error && <p role="alert" className="text-tone-rose">{error}</p>}
    <div className="flex items-center gap-2"><strong>Run history</strong>
      <button type="button" className={button} onClick={() => setReload(v => v + 1)}>Refresh</button></div>
    {ready && !history.length && <p>No recorded runs for this criterion.</p>}
    {history.map(run => <details key={run.id}><summary className="cursor-pointer">
      {run.status.toUpperCase()} · {run.commit.slice(0, 12)}{run.dirty && ' (working tree modified)'} · draft r{run.revision} · run #{run.id}
      {run.decision_record && ` · ${run.decision_record.decision} (${run.decision_record.attempt_number}/${run.decision_record.max_attempts})`}
    </summary>
    <pre className="whitespace-pre-wrap break-words">{run.output}</pre>
    {run.decision_record ? (
      <div className="mt-2 space-y-1 rounded border border-line bg-inset p-2.5 text-xs">
        <p>
          <strong>Decision:</strong> {run.decision_record.decision} · <strong>Attempt</strong> {run.decision_record.attempt_number} of {run.decision_record.max_attempts} ({run.decision_record.remaining_budget} remaining)
        </p>
        <p><strong>Execution mode:</strong> {run.decision_record.engine_mode} · <strong>Model availability:</strong> {run.decision_record.model_available ? (run.decision_record.model_version || 'available') : 'Unavailable (deterministic policies active)'}</p>
        <p><strong>Execution outcome:</strong> {run.decision_record.execution_outcome} · <strong>Stop/Policy rule:</strong> {run.decision_record.triggered_policy} ({run.decision_record.policy_rule_id})</p>
        <p><strong>Decision reason:</strong> {run.decision_record.decision_reason}</p>
        {run.decision_record.explanation?.what_was_tested && <p><strong>What was tested:</strong> {run.decision_record.explanation.what_was_tested}</p>}
        {run.decision_record.explanation?.what_was_observed && <p><strong>What was observed:</strong> {run.decision_record.explanation.what_was_observed}</p>}
        {run.decision_record.explanation?.suspected_causes && run.decision_record.explanation.suspected_causes.length > 0 && (
          <p><strong>Suspected cause:</strong> {run.decision_record.explanation.suspected_causes.join(' ')}</p>
        )}
        {run.decision_record.explanation?.uncertainties && run.decision_record.explanation.uncertainties.length > 0 && (
          <p><strong>Uncertainties:</strong> {run.decision_record.explanation.uncertainties.join(' ')}</p>
        )}
        {run.decision_record.explanation?.next_check && <p><strong>Next check:</strong> {run.decision_record.explanation.next_check}</p>}
        {run.decision_record.explanation?.supporting_run_ids && (
          <p><strong>Supporting evidence:</strong> Runs {run.decision_record.explanation.supporting_run_ids.join(', ')}</p>
        )}
      </div>
    ) : run.insight && (
      <div className="mt-2 space-y-1 rounded border border-line bg-inset p-2.5 text-xs">
        <p className="text-muted">Historical review (preserved)</p>
        <p><strong>Attempt {run.attempt} · {run.insight.decision}</strong></p>
        <p>{run.insight.observation}</p>
        <p><strong>Possible cause</strong> {run.insight.possible_cause}</p>
        <p><strong>Uncertainty</strong> {run.insight.uncertainty}</p>
        <p><strong>Next check</strong> {run.insight.next_check}</p>
        <p>Evidence from runs {run.insight.run_ids.join(', ')}</p>
      </div>
    )}</details>)}
  </section>;
}
