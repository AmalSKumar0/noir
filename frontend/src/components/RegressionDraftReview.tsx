import { useEffect, useState } from 'react';
import { CheckCircle2, XCircle } from 'lucide-react';
import RegressionPilot from './RegressionPilot';
import { apiFetch } from '../utils/api';

interface Criterion {
  criterion: string;
  expected: string;
  actual: string;
  passed: boolean;
}

interface Content {
  setup: string;
  action: string;
  assertion: string;
  evidence_references: string[];
  open_questions: string[];
}

export interface Draft {
  criterion_index: number;
  revision: number;
  evidence: Record<string, string>;
  content: Content;
}

const fieldClass = 'mt-1 block w-full rounded border border-line bg-panel px-2 py-1.5 text-xs text-ink';
const buttonClass = 'rounded border border-line px-2.5 py-1.5 text-xs font-medium text-accent hover:bg-inset disabled:opacity-50';

function sourceLabel(key: string) {
  const labels: Record<string, string> = {
    criterion_expected: 'Criterion expectation',
    report_expected: 'Report expectation',
    developer_expected: 'Developer-supplied expectation',
    actual: 'Criterion observation',
    observed_behavior: 'Report observation',
  };
  return labels[key] || key.replace(/[._]/g, ' ');
}

export async function requestDrafts(url: string, method: string, payload?: object) {
  const response = await apiFetch(url, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: payload ? JSON.stringify(payload) : undefined,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = data.detail || Object.values(data).flat().join(' ') || 'Could not access test drafts.';
    throw Object.assign(new Error(detail), { code: data.code, status: response.status });
  }
  return data;
}

export function CriterionEditor({ title, index, saved, url, sourceId, requirement = false, onSaved }: {
  title: string; index: number; saved?: Draft; url: string; sourceId: number; requirement?: boolean; onSaved: (draft: Draft) => void;
}) {
  const [editing, setEditing] = useState<Content | null>(null);
  const [expectation, setExpectation] = useState('');
  const [needsExpectation, setNeedsExpectation] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [conflict, setConflict] = useState(false);

  async function submit() {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const updating = Boolean(editing && saved);
      const draft: Draft = updating
        ? await requestDrafts(url, 'PATCH', { criterion_index: index, revision: saved!.revision, content: { ...editing, open_questions: editing!.open_questions.map(q => q.trim()).filter(Boolean) } })
        : await requestDrafts(url, 'POST', { criterion_index: index, criterion: title, expected_behavior: expectation });
      onSaved(draft);
      setEditing(draft.content);
      setNotice(updating ? 'Changes saved.' : 'Draft saved for review.');
      setNeedsExpectation(false);
    } catch (err) {
      if (err instanceof Error && 'code' in err && err.code === 'expected_behavior_required') setNeedsExpectation(true);
      if (editing && err instanceof Error && 'status' in err && err.status === 409) setConflict(true);
      setError(err instanceof Error ? err.message : 'Could not save this draft.');
    } finally {
      setBusy(false);
    }
  }

  async function reopen() {
    setBusy(true);
    try {
      const drafts: Draft[] = await requestDrafts(url, 'GET');
      const latest = drafts.find(draft => draft.criterion_index === index);
      if (!latest) throw new Error('Saved draft could not be found.');
      onSaved(latest);
      setEditing(latest.content);
      setConflict(false);
      setError('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not reopen the draft.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="no-print mt-2 space-y-2">
      {editing && saved ? (
        <fieldset disabled={busy} className="space-y-3 rounded border border-line bg-inset p-3">
          <legend className="px-1 font-semibold text-ink">Regression test draft</legend>
          {(['setup', 'action', 'assertion'] as const).map(field => (
            <label key={field} className="block font-medium capitalize">{field}
              <textarea className={fieldClass} rows={2} maxLength={3000} value={editing[field]}
                onChange={e => { setNotice(''); setEditing({ ...editing, [field]: e.target.value }); }} />
            </label>
          ))}
          <div>
            <p className="font-semibold">Cited evidence</p>
            <dl className="mt-1 space-y-1">
              {editing.evidence_references.map(ref => (
                <div key={ref}><dt className="inline font-medium">{sourceLabel(ref)} · </dt>
                  <dd className="inline break-words">{saved.evidence[ref]}</dd></div>
              ))}
            </dl>
          </div>
          <label className="block">Open questions (one per line)
            <textarea className={fieldClass} rows={2} value={editing.open_questions.join('\n')}
              onChange={e => { setNotice(''); setEditing({ ...editing, open_questions: e.target.value.split('\n') }); }} />
          </label>
          <div className="flex flex-wrap gap-2">
            <button type="button" className={buttonClass} disabled={conflict || !editing.setup.trim() || !editing.action.trim() || !editing.assertion.trim()}
              onClick={submit}>{busy ? 'Saving…' : 'Save changes'}</button>
            {conflict && <button type="button" className={buttonClass} onClick={reopen}>Discard edits and reopen latest</button>}
            <button type="button" className={buttonClass} onClick={() => {
              setEditing(null); setNotice(''); setError('');
            }}>{'Close' + (JSON.stringify(editing) !== JSON.stringify(saved.content) ? ' and discard edits' : '')}</button>
          </div>
          <RegressionPilot key={saved.revision} url={url} index={index} revision={saved.revision} sourceId={sourceId} requirement={requirement}
            unsaved={JSON.stringify(editing) !== JSON.stringify(saved.content)} />
        </fieldset>
      ) : (
        <>
          {needsExpectation && <label className="block">Expected behavior for this criterion
            <textarea className={fieldClass} rows={2} maxLength={2000} value={expectation} onChange={e => setExpectation(e.target.value)} />
          </label>}
          <button type="button" className={buttonClass} disabled={busy || (needsExpectation && !expectation.trim())}
            onClick={() => saved ? reopen() : submit()}>
            {busy ? 'Loading draft…' : saved ? 'Open saved draft' : 'Draft regression test'}
          </button>
        </>
      )}
      {error && <p role="alert" className="text-tone-rose">{error}</p>}
      {notice && <p role="status" className="text-muted">{notice}</p>}
    </div>
  );
}

export default function RegressionDraftReview({ criteria, projectId, experimentId }: {
  criteria: Criterion[]; projectId: number; experimentId: number;
}) {
  const url = `/api/project/${projectId}/faults/${experimentId}/test-drafts/`;
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);
  const [ready, setReady] = useState(false);
  const hasFailed = criteria.some(c => c.passed === false);
  useEffect(() => {
    if (!hasFailed) return;
    let active = true;
    setError('');
    requestDrafts(url, 'GET').then(data => {
      if (active) { setDrafts(data); setReady(true); }
    }).catch(() => { if (active) setError('Could not load saved drafts.'); });
    return () => { active = false; };
  }, [url, attempt, hasFailed]);

  return <div className="space-y-1.5 pt-1">
    <span className="text-[10px] text-muted uppercase block">Evaluated acceptance criteria</span>
    {criteria.map((criterion, index) => (
      <div key={index} className="bg-panel p-2 rounded border border-line flex items-start gap-2 text-[11px]">
        {criterion.passed ? <CheckCircle2 className="w-3.5 h-3.5 text-tone-emerald shrink-0" />
          : <XCircle className="w-3.5 h-3.5 text-tone-rose shrink-0" />}
        <div className="min-w-0 flex-1">
          <strong className="text-ink">{criterion.criterion}</strong>
          <div className="text-muted">Expected: {criterion.expected || 'Unspecified'} · Observed: {criterion.actual}</div>
          {criterion.passed === false && ready && <CriterionEditor title={criterion.criterion} index={index} url={url} sourceId={experimentId}
            saved={drafts.find(draft => draft.criterion_index === index)}
            onSaved={draft => setDrafts(previous => [...previous.filter(d => d.criterion_index !== index), draft])} />}
        </div>
      </div>
    ))}
    {error && <p role="alert">{error} <button type="button" className={buttonClass} onClick={() => setAttempt(n => n + 1)}>Retry</button></p>}
  </div>;
}
