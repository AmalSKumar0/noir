import { useEffect, useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { apiFetch } from '../utils/api';

interface Candidate {
  test_id: string; run__commit: string; run__environment: string;
  passes: number; failures: number; first_passes: number; series_count: number;
  pass_run: number; fail_run: number;
}
interface Evidence {
  id: number; series: string; attempt: number; commit: string; environment: string; dirty: boolean;
  cases: {test_id: string; outcome: string; message: string; duration_ms: number}[];
}

const button = 'rounded border border-line px-2.5 py-1.5 text-xs font-medium text-accent hover:bg-inset disabled:opacity-50';
const field = 'mt-1 block w-full rounded border border-line bg-canvas px-2 py-1.5 text-ink';
async function request<T>(url: string, body?: object): Promise<T> {
  const response = await apiFetch(url, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {});
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || Object.entries(data).map(([k,v]) => k + ': ' + v).join(' ') || 'Request failed.');
  return data;
}

function evidenceLink(id: number, test?: string) {
  const params = new URLSearchParams({ caseRun: String(id) });
  if (test) params.set('caseTest', test);
  return '?' + params.toString();
}

function ImportJUnit({ endpoint, onImported }: { endpoint: string; onImported: () => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<{run_id: number; cases: number} | null>(null);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setResult(null); setError('');
    const data = new FormData(event.currentTarget);
    const file = data.get('report');
    if (!(file instanceof File) || file.size > 1_000_000) { setError('Select a JUnit XML file up to 1 MB.'); return; }
    setBusy(true);
    try {
      const saved = await request<{run_id: number; cases: number}>(endpoint + 'junit/', {
        xml: await file.text(), commit: data.get('commit'), environment: data.get('environment'),
        series: data.get('series'), attempt: Number(data.get('attempt')),
      });
      setResult(saved); onImported();
    } catch (e) { setError(e instanceof Error ? e.message : 'Import failed.'); }
    finally { setBusy(false); }
  }
  return <details className="rounded border border-line p-3">
    <summary className="cursor-pointer font-medium text-ink">Import JUnit results</summary>
    <form onSubmit={submit} className="mt-3 space-y-3">
      <label className="block">JUnit XML<input required className={field} type="file" accept=".xml,application/xml,text/xml" name="report" /></label>
      <div className="grid gap-2 sm:grid-cols-2">
        <label>Full Git commit SHA<input required className={field} name="commit" pattern="[a-fA-F0-9]{40}|[a-fA-F0-9]{64}" /></label>
        <label>Environment<input required className={field} name="environment" maxLength={120} placeholder="linux-python3.14-postgres" /></label>
        <label>Run series<input required className={field} name="series" maxLength={160} placeholder="CI job or workflow run ID" /></label>
        <label>Attempt<input required className={field} name="attempt" type="number" min={1} max={10000} defaultValue={1} /></label>
      </div>
      <p className="text-muted">Use the same series ID for retries and a new ID for an independent run.</p>
      <button className={button} disabled={busy}>{busy ? 'Importing…' : 'Import report'}</button>
      {error && <p role="alert" className="text-tone-rose">{error}</p>}
      {result && <p role="status">{result.cases} cases recorded in <Link className="underline" to={evidenceLink(result.run_id)}>run #{result.run_id}</Link>.</p>}
    </form>
  </details>;
}

function CandidateRow({ row, endpoint }: { row: Candidate; endpoint: string }) {
  const [summary, setSummary] = useState<{summary: string; runs: number[]} | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [groups, setGroups] = useState<{message: string; samples: number; run: number}[] | null>(null);
  const [loadingGroups, setLoadingGroups] = useState(false);
  async function showGroups() {
    setError('');
    setLoadingGroups(true);
    try {
      const query = new URLSearchParams({
        test_id: row.test_id, pass_run: String(row.pass_run), fail_run: String(row.fail_run),
      });
      const data = await request<{groups: NonNullable<typeof groups>}>(endpoint + 'failure-groups/?' + query);
      setGroups(data.groups);
    } catch (e) { setError(e instanceof Error ? e.message : 'Could not load failure messages.'); }
    finally { setLoadingGroups(false); }
  }
  async function summarize() {
    setError(''); setBusy(true);
    try { setSummary(await request(endpoint + 'candidates/', { test_id: row.test_id, pass_run: row.pass_run, fail_run: row.fail_run })); }
    catch (e) { setError(e instanceof Error ? e.message : 'Summary unavailable.'); }
    finally { setBusy(false); }
  }
  return <article className="rounded border border-line p-3 space-y-2">
    <h4 className="font-mono font-semibold break-all text-ink">{row.test_id}</h4>
    <p className="text-muted">{row.run__commit.slice(0,12)} · {row.run__environment} · {row.passes + row.failures} observations across {row.series_count} run series</p>
    <p>{row.failures} failed · {row.first_passes} first-attempt passes · {row.passes-row.first_passes} retry passes</p>
    <div className="flex flex-wrap gap-3 items-center">
      <Link className="text-accent underline" to={evidenceLink(row.fail_run,row.test_id)}>Failed run #{row.fail_run}</Link>
      <Link className="text-accent underline" to={evidenceLink(row.pass_run,row.test_id)}>Passed run #{row.pass_run}</Link>
      {groups === null && <button type="button" className={button} disabled={loadingGroups} onClick={showGroups}>
        {loadingGroups ? 'Loading messages…' : 'Show failure messages'}
      </button>}
      <button type="button" className={button} disabled={busy} onClick={summarize}>{busy ? 'Summarizing…' : 'Summarize failures'}</button>
    </div>
    {groups && <div className="space-y-2">
      <h5 className="font-medium text-ink">Most frequent failure messages (up to 5)</h5>
      {groups.map(group => <div key={group.run} className="rounded bg-inset p-2">
        <pre className="whitespace-pre-wrap break-words">{group.message || 'No message recorded'}</pre>
        <span>{group.samples} {group.samples === 1 ? 'failure' : 'failures'} · </span>
        <Link className="text-accent underline" to={evidenceLink(group.run, row.test_id)}>Run #{group.run}</Link>
      </div>)}
    </div>}
    {summary && <div className="rounded bg-inset p-2"><p>{summary.summary}</p>
      <div className="mt-2 flex flex-wrap gap-2">{summary.runs.map(id => <Link key={id} className="text-accent underline" to={evidenceLink(id,row.test_id)}>Run #{id}</Link>)}</div>
    </div>}
    {error && <p role="alert" className="text-tone-rose">{error}</p>}
  </article>;
}

function RunEvidence({ endpoint, id, test }: { endpoint: string; id: string; test: string }) {
  const [evidence, setEvidence] = useState<Evidence | null>(null);
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    request<Evidence>(endpoint+'runs/'+encodeURIComponent(id)+'/?'+new URLSearchParams(test ? {test_id:test} : {}))
      .then(data => { if (active) setEvidence(data); }).catch(e => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [endpoint,id,test]);
  return <article className="rounded border border-line bg-inset p-3 space-y-2" aria-label="Run evidence">
    <div className="flex justify-between"><strong>Run #{id}</strong><Link to="?" className="text-accent underline">Close evidence</Link></div>
    {error ? <p role="alert">{error}</p> : evidence ? <>
      <p className="break-all">{evidence.commit} · {evidence.environment} · {evidence.series} · attempt {evidence.attempt}{evidence.dirty && ' · modified working tree'}</p>
      <div className="max-h-72 overflow-auto space-y-2">{evidence.cases.map(c => <div key={c.test_id} className="rounded bg-panel p-2">
        <p className="break-all font-mono">{c.test_id} · {c.outcome} · {c.duration_ms} ms</p>
        {c.message && <pre className="mt-1 whitespace-pre-wrap break-words">{c.message}</pre>}
      </div>)}</div>
    </> : <p>Loading evidence…</p>}
  </article>;
}

export default function CaseHistory({ projectId }: { projectId: string | number }) {
  const endpoint = `/api/project/${projectId}/case-history/`;
  const [params] = useSearchParams();
  const [rows, setRows] = useState<Candidate[]>([]);
  const [offset, setOffset] = useState(0);
  const [more, setMore] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  useEffect(() => {
    const reload = () => { setOffset(0); setRefresh(n => n+1); };
    window.addEventListener('noir_run_completed', reload);
    return () => window.removeEventListener('noir_run_completed', reload);
  }, []);
  useEffect(() => {
    let active = true;
    setLoading(true); setError('');
    request<{candidates: Candidate[]; has_more: boolean}>(endpoint + 'candidates/?offset=' + offset).then(data => {
      if (active) { setRows(data.candidates); setMore(data.has_more); }
    }).catch(e => { if (active) setError(e.message); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [endpoint, offset, refresh]);
  const id = params.get('caseRun'), test = params.get('caseTest') || '';
  return <section className="space-y-3 rounded-lg border border-line bg-panel p-4 text-xs text-secondary">
    <div className="flex justify-between items-center"><h3 className="text-sm font-semibold text-ink">Flaky-test candidates</h3>
      <button className={button} type="button" onClick={() => setRefresh(n => n+1)}>Refresh</button></div>
    <ImportJUnit endpoint={endpoint} onImported={() => window.dispatchEvent(new Event('noir_run_completed'))} />
    {id && <RunEvidence key={id+':'+test} endpoint={endpoint} id={id} test={test} />}
    {error ? <p role="alert">{error}</p> : loading ? <p>Loading test history…</p> : rows.length
      ? rows.map(row => <CandidateRow key={JSON.stringify([row.test_id,row.run__commit,row.run__environment,row.passes,row.failures])} row={row} endpoint={endpoint} />)
      : <p>No test has both passed and failed at the same commit in the same environment.</p>}
    {(offset>0 || more) && <div className="flex gap-2"><button type="button" className={button} disabled={!offset || loading} onClick={() => setOffset(n=>n-50)}>Previous</button>
      <button type="button" className={button} disabled={!more || loading} onClick={() => setOffset(n=>n+50)}>Next</button></div>}
  </section>;
}
