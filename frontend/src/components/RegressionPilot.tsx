import { useEffect, useState } from 'react';
import { apiFetch } from '../utils/api';

interface Artifact { source: string; digest: string; revision: number }
interface Run { id: number; revision: number; commit: string; dirty: boolean; status: string; output: string }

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
      if (active) { setApproval(data.approval); setHistory(data.history); setReady(true); }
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
      if (!response.ok) throw new Error(data.detail || Object.entries(data).map(([k,v]) => k + ': ' + v).join(' '));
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
    <h4 className="font-semibold text-ink">Executable pytest test · draft revision {revision}</h4>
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
      <p>Place the file alongside the project’s pytest tests. Run this from the connected workspace with the Noir Python agent on each revision.</p>
      <code className="block break-all">noir regression {requirement && '--requirement '}{sourceId} {index} {approval.revision} tests/{filename}</code>
    </>}
    {error && <p role="alert" className="text-tone-rose">{error}</p>}
    <div className="flex items-center gap-2"><strong>Run history</strong>
      <button type="button" className={button} onClick={() => setReload(v => v + 1)}>Refresh</button></div>
    {ready && !history.length && <p>No recorded runs for this criterion.</p>}
    {history.map(run => <details key={run.id}><summary className="cursor-pointer">
      {run.status.toUpperCase()} · {run.commit.slice(0, 12)}{run.dirty && ' (working tree modified)'} · draft r{run.revision} · run #{run.id}
    </summary><pre className="whitespace-pre-wrap break-words">{run.output}</pre></details>)}
  </section>;
}
