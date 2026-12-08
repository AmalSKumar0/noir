import { useEffect, useState } from 'react';
import { CriterionEditor, requestDrafts, type Draft } from './RegressionDraftReview';

interface Behavior { title: string; excerpt: string; questions: string[]; answers: string[] }
interface Requirement { id: number; text: string; revision: number; behaviors: Behavior[]; drafts: Draft[] }
type Summary = Pick<Requirement, 'id' | 'text'>;

const button = 'rounded border border-line px-3 py-1.5 font-medium text-accent hover:bg-inset disabled:opacity-50';
const field = 'block w-full rounded border border-line bg-canvas p-2 text-ink';

function BehaviorReview({ behavior, index, source, endpoint, update }: {
  behavior: Behavior; index: number; source: Requirement; endpoint: string; update: (r: Requirement) => void;
}) {
  const [answers, setAnswers] = useState([...behavior.answers]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const draft = source.drafts.find(d => d.criterion_index === index);
  const dirty = answers.some((a, i) => a !== behavior.answers[i]);
  const unanswered = answers.filter(answer => !answer.trim()).length;
  const ready = !dirty && unanswered === 0;

  async function save() {
    setBusy(true);
    setError('');
    try {
      const saved: Requirement = await requestDrafts(endpoint, 'PATCH', { criterion_index: index, revision: source.revision, answers });
      setAnswers(saved.behaviors[index].answers);
      update(saved);
    } catch (e) { setError(e instanceof Error ? e.message : 'Could not save answers.'); }
    finally { setBusy(false); }
  }

  return <article className="space-y-2 rounded border border-line p-3">
    <h4 className="font-semibold text-ink">{behavior.title}</h4>
    <blockquote className="border-l-2 border-line pl-3 text-secondary">{behavior.excerpt}</blockquote>
    {behavior.questions.map((question, i) => <label key={i} className="block">{question}
      <textarea className={field} rows={1} maxLength={1000} disabled={busy || Boolean(draft)} value={answers[i]}
        onChange={e => setAnswers(old => old.map((v, n) => n === i ? e.target.value : v))} />
    </label>)}
    {!!answers.length && !draft && <div className="flex flex-wrap items-center gap-3">
      <button type="button" className={button} disabled={busy || !dirty} onClick={save}>{busy ? 'Saving…' : 'Save answers'}</button>
      <span className="text-muted">{unanswered} unanswered</span>
    </div>}
    {error && <p role="alert" className="text-tone-rose">{error}</p>}
    {(draft || ready) && <CriterionEditor title={behavior.title} index={index} saved={draft} requirement
      sourceId={source.id} url={endpoint + 'test-drafts/'}
      onSaved={saved => update({ ...source, drafts: [...source.drafts.filter(d => d.criterion_index !== index), saved] })} />}
  </article>;
}

function RequirementReview({ endpoint }: { endpoint: string }) {
  const [source, setSource] = useState<Requirement | null>(null);
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    setSource(null);
    setError('');
    requestDrafts(endpoint, 'GET').then(data => { if (active) setSource(data); })
      .catch(e => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [endpoint, attempt]);
  if (error) return <p role="alert">{error} <button className={button} onClick={() => setAttempt(n => n + 1)}>Retry</button></p>;
  if (!source) return <p role="status">Loading behaviors…</p>;
  return <div className="space-y-3">
    <p className="whitespace-pre-wrap text-ink">{source.text}</p>
    {source.behaviors.map((behavior, index) => <BehaviorReview key={index} behavior={behavior} index={index} source={source}
      endpoint={endpoint} update={setSource} />)}
    <button type="button" className={button} onClick={() => setAttempt(n => n + 1)}>Reopen saved requirement</button>
  </div>;
}

export default function RequirementsWorkspace({ projectId }: { projectId: number | string }) {
  const endpoint = `/api/project/${projectId}/requirements/`;
  const [items, setItems] = useState<Summary[]>([]);
  const [selected, setSelected] = useState(0);
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    requestDrafts(endpoint, 'GET').then((data: Summary[]) => {
      if (active) { setItems(data); setSelected(data[0]?.id || 0); }
    }).catch(e => { if (active) setError(e.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [endpoint, attempt]);

  async function create() {
    setBusy(true); setError('');
    try {
      const item: Requirement = await requestDrafts(endpoint, 'POST', { text });
      setItems(old => [item, ...old]); setSelected(item.id); setText('');
    } catch (e) { setError(e instanceof Error ? e.message : 'Could not analyze the requirement.'); }
    finally { setBusy(false); }
  }

  return <section className="space-y-4 rounded-lg border border-line bg-panel p-4 text-sm text-secondary">
    <h3 className="font-semibold text-ink">Draft from requirement</h3>
    <label className="block">Acceptance criteria
      <textarea rows={3} className={field} value={text} maxLength={3000} disabled={busy} onChange={e => setText(e.target.value)} />
    </label>
    <button type="button" className={button} disabled={!text.trim() || busy || loading} onClick={create}>
      {busy ? 'Analyzing…' : 'Identify test behaviors'}
    </button>
    {error && <p role="alert" className="text-tone-rose">{error} <button type="button" className={button} onClick={() => setAttempt(n => n + 1)}>Reload list</button></p>}
    {items.length > 0 && <label className="block">Saved requirements
      <select className={field} value={selected} onChange={e => setSelected(Number(e.target.value))}>
        {items.map(r => <option key={r.id} value={r.id}>#{r.id} · {r.text.slice(0, 100)}</option>)}
      </select>
    </label>}
    {selected > 0 && <RequirementReview key={selected} endpoint={endpoint + selected + '/'} />}
  </section>;
}
