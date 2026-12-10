import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { apiFetch } from '../utils/api';

interface SelectedTest {
  test_id: string;
  recent_failures: number;
  historical_samples: number;
  estimated_duration_ms: number;
  reason: string[];
}

interface Selection {
  id: number;
  base_commit: string;
  head_commit: string;
  environment: string;
  changed_files: string[];
  full_suite_required: boolean;
  selected_tests: SelectedTest[];
  explanation: string;
  created_at: string;
  evaluation: null | {
    tests_observed: number;
    failed_tests: number;
    missed_failures: { test_id: string; run_id: number }[];
    missed_failure_count: number;
    predicted_tests_observed: number;
    estimated_runtime_saved_percent: number | null;
  };
}

const endpoint = (projectId: string | number) => `/api/project/${projectId}/test-selection/`;

async function loadSelections(projectId: string | number): Promise<Selection[]> {
  const response = await apiFetch(endpoint(projectId));
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || 'Could not load pull request recommendations.');
  return data;
}

function RunLink({ id, test, analyticsPath }: { id: number; test: string; analyticsPath: string }) {
  const query = new URLSearchParams({ caseRun: String(id), caseTest: test });
  return <Link className="text-accent underline" to={`${analyticsPath}?${query}`}>
    View failure
  </Link>;
}

function Recommendation({ selection, projectId, analyticsPath }: { selection: Selection; projectId: string | number; analyticsPath: string }) {
  const [runs, setRuns] = useState<{ candidates: { test_id: string; run__commit: string; run__environment: string; passes: number; failures: number; first_passes: number; series_count: number; pass_run: number; fail_run: number }[] } | null>(null);
  const [expanded, setExpanded] = useState(false);
  useEffect(() => {
    if (!expanded || runs) return;
    let active = true;
    apiFetch(`/api/project/${projectId}/case-history/candidates/`).then(response => response.json())
      .then(data => { if (active) setRuns(data); });
    return () => { active = false; };
  }, [expanded, projectId, runs]);

  const byId = new Map((runs?.candidates || []).map(item => [item.test_id, item]));
  return <article className="space-y-3 rounded-lg border border-line bg-canvas p-3">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h4 className="font-semibold text-ink">PR head {selection.head_commit.slice(0, 12)}</h4>
      <span className="text-muted">{selection.environment} · {new Date(selection.created_at).toLocaleString()}</span>
    </div>
    <p>{selection.explanation}</p>
    <div className="flex flex-wrap gap-2 text-muted">
      {selection.changed_files.map(file => <code key={file} className="rounded bg-inset px-1.5 py-0.5">{file}</code>)}
    </div>
    <p className={selection.full_suite_required ? 'font-semibold text-tone-amber' : 'font-semibold text-tone-emerald'}>
      {selection.full_suite_required ? 'Run the full suite. Some changes have no test mapping.' : 'Mapped subset available. Run the full suite in CI to measure missed failures.'}
    </p>
    {!!selection.selected_tests.length && <div className="overflow-x-auto">
      <table className="w-full text-left">
        <thead><tr><th className="py-1 pr-3">Test</th><th className="py-1 px-3">Recent failures</th><th className="py-1 pl-3">Why included</th></tr></thead>
        <tbody>{selection.selected_tests.map(test => <tr key={test.test_id} className="border-t border-line">
          <td className="py-2 pr-3 font-mono">{test.test_id}</td><td className="px-3">{test.recent_failures} / {test.historical_samples}</td>
          <td className="py-2 pl-3">{test.reason.join(' ')}</td>
        </tr>)}</tbody>
      </table>
    </div>}
    {selection.evaluation ? <div className="rounded border border-line bg-panel p-3">
      <h5 className="font-semibold text-ink">Full CI comparison</h5>
      <p>Observed {selection.evaluation.tests_observed} tests and {selection.evaluation.failed_tests} failures.</p>
      <p>Recommended tests present in the run {selection.evaluation.predicted_tests_observed}.</p>
      {selection.evaluation.estimated_runtime_saved_percent !== null && <p>Estimated runtime saved {selection.evaluation.estimated_runtime_saved_percent}%.</p>}
      {selection.evaluation.missed_failure_count ? <ul className="mt-1 list-inside list-disc text-tone-rose">
        {selection.evaluation.missed_failures.map(test => <li key={test.test_id} className="font-mono">
          Missed failure · {test.test_id} · <RunLink id={test.run_id} test={test.test_id} analyticsPath={analyticsPath} />
        </li>)}
      </ul> : <p className="text-tone-emerald">No failures outside the recommended set in this run.</p>}
      {expanded && runs?.candidates.filter(candidate => candidate.run__commit === selection.head_commit && selection.selected_tests.some(test => test.test_id === candidate.test_id)).map(candidate =>
        <div key={candidate.test_id} className="mt-2">{candidate.test_id} · <RunLink id={candidate.fail_run} test={candidate.test_id} analyticsPath={analyticsPath} /></div>)}
      <button className="mt-2 text-accent underline" type="button" onClick={() => setExpanded(value => !value)}>
        {expanded ? 'Hide flaky test evidence' : 'Show flaky test evidence'}
      </button>
    </div> : <p className="text-muted">Evaluation will appear after full CI imports JUnit results for this commit and environment.</p>}
  </article>;
}

export default function PullRequestTests({ projectId, analyticsPath }: { projectId: string | number; analyticsPath: string }) {
  const [selections, setSelections] = useState<Selection[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    setLoading(true); setError('');
    loadSelections(projectId).then(data => { if (active) setSelections(data); })
      .catch(e => { if (active) setError(e.message); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [projectId, attempt]);
  useEffect(() => {
    const refresh = () => setAttempt(value => value + 1);
    window.addEventListener('noir_run_completed', refresh);
    return () => window.removeEventListener('noir_run_completed', refresh);
  }, []);

  return <section className="space-y-3 rounded-lg border border-line bg-panel p-4 text-sm text-secondary">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h3 className="font-semibold text-ink">Pull request test selection</h3>
      <button className="text-accent underline" type="button" onClick={() => setAttempt(value => value + 1)}>Refresh</button>
    </div>
    <div>
      <p>Run <code>noir recommend --base origin/main</code> from CI or your checkout. Map changed source paths to JUnit test IDs in the committed <code>noir.test-map.json</code>.</p>
      <pre className="mt-2 overflow-x-auto rounded bg-inset p-2 text-xs">{`{
  "src/payments/**": ["tests/test_payments.py::test_retry", "tests/test_payments.py::test_refund"]
}`}</pre>
    </div>
    {error ? <p role="alert" className="text-tone-rose">{error} <button className="underline" onClick={() => setAttempt(n => n + 1)}>Retry</button></p>
      : loading ? <p>Loading recommendations…</p>
      : selections.length ? selections.map(selection => <Recommendation key={selection.id} selection={selection} projectId={projectId} analyticsPath={analyticsPath} />)
      : <p>No pull request recommendations have been recorded for this project.</p>}
  </section>;
}
