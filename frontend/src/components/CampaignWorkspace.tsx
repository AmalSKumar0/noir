import { useCallback, useEffect, useState, type FormEvent } from 'react';
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  FileText,
  Pause,
  Play,
  RefreshCw,
  ShieldAlert,
  Square,
  XCircle,
} from 'lucide-react';
import { apiFetch, getWsBaseUrl } from '../utils/api';
import { getAccessToken } from '../utils/auth';

interface ApprovedTestOption {
  approval_id: number;
  test_id: string;
  revision: number;
  digest: string;
  source_kind: string;
  source_id: number;
  criterion_index: number;
  assertion: string;
  target: string;
}

interface CampaignItem {
  id: number;
  approval_id: number;
  test_id: string;
  pinned_revision: number;
  mandatory: boolean;
  max_attempts: number;
  attempts_reserved: number;
  attempts_completed: number;
  status: string;
  last_decision: string;
  last_decision_reason: string;
}

interface FaultLease {
  id: number;
  fault_type: string;
  target: string;
  status: string;
  cleaned_at: string | null;
}

interface Campaign {
  id: number;
  campaign_uid: string;
  name: string;
  objective: string;
  environment: string;
  strategy: string;
  execution_mode: string;
  status: string;
  is_terminal: boolean;
  max_total_attempts: number;
  max_attempts_per_test: number;
  max_duration_seconds: number;
  execution_timeout_seconds: number;
  max_concurrency: number;
  stop_on_failure: boolean;
  attempts_reserved: number;
  attempts_completed: number;
  remaining_budget: number;
  passed_attempts: number;
  failed_attempts: number;
  error_attempts: number;
  final_outcome: string;
  stop_reason: string;
  cleanup_status: string;
  emergency_stopped: boolean;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  items: CampaignItem[];
  fault_leases: FaultLease[];
}

interface AttemptRecord {
  id: number;
  attempt_uid: string;
  test_id: string;
  test_revision: number;
  attempt_number: number;
  infra_retry_number: number;
  runner_identifier: string;
  test_run_id: number | null;
  status: string;
  assertion_outcome: string;
  decision: string;
  decision_reason: string;
  cleanup_status: string;
  duration_ms: number | null;
}

interface CampaignEventRecord {
  id: number;
  event_type: string;
  from_status: string;
  to_status: string;
  reason: string;
  created_at: string;
}

interface CampaignReportData {
  engine_mode: string;
  ml_model_available: boolean;
  campaign_id: number;
  name: string;
  objective: string;
  status: string;
  final_outcome: string;
  stopping_reason: string;
  cleanup_status: string;
  total_execution_time_seconds: number | null;
  summary: {
    tests_selected: number;
    tests_executed: number;
    tests_not_executed_count: number;
    tests_not_executed: string[];
    tests_passed: number;
    assertion_failures: number;
    infrastructure_failures: number;
    tests_skipped: number;
  };
  budget_utilization: {
    attempts_reserved: number;
    attempts_completed: number;
    max_total_attempts: number;
    utilization_percent: number;
  };
  safety_events: { id: number; event_type: string; reason: string; created_at: string }[];
  cleanup_outcomes: { fault_lease_id: number; fault_type: string; target: string; status: string }[];
  remaining_uncertainties: string[];
}

const inputCls = 'mt-1 block w-full rounded border border-line bg-canvas px-2.5 py-1.5 text-xs text-ink';
const btnCls = 'inline-flex items-center gap-1.5 rounded border border-line px-2.5 py-1.5 text-xs font-medium text-ink hover:bg-inset disabled:opacity-50 cursor-pointer';

export default function CampaignWorkspace({
  projectId,
  connectionCode,
}: {
  projectId: number | string;
  connectionCode?: string;
}) {
  const base = `/api/project/${projectId}/campaigns/`;
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [approvedTests, setApprovedTests] = useState<ApprovedTestOption[]>([]);
  const [selectedCampaignId, setSelectedCampaignId] = useState<number | null>(null);
  const [attempts, setAttempts] = useState<AttemptRecord[]>([]);
  const [events, setEvents] = useState<CampaignEventRecord[]>([]);
  const [report, setReport] = useState<CampaignReportData | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  // Create form state
  const [name, setName] = useState('');
  const [objective, setObjective] = useState('');
  const [environment, setEnvironment] = useState('development');
  const [strategy, setStrategy] = useState('sequential');
  const [maxTotal, setMaxTotal] = useState(6);
  const [maxPerTest, setMaxPerTest] = useState(3);
  const [maxConcurrency, setMaxConcurrency] = useState(1);
  const [maxDuration, setMaxDuration] = useState(600);
  const [stopOnFailure, setStopOnFailure] = useState(true);
  const [selectedApprovalIds, setSelectedApprovalIds] = useState<number[]>([]);

  const loadWorkspace = useCallback(async () => {
    setError('');
    try {
      const [campRes, testsRes] = await Promise.all([
        apiFetch(base),
        apiFetch(base + 'approved-tests/'),
      ]);
      const campData = await campRes.json().catch(() => []);
      const testsData = await testsRes.json().catch(() => []);
      if (!campRes.ok) throw new Error(campData.detail || 'Could not load campaigns.');
      const list: Campaign[] = Array.isArray(campData) ? campData : campData.results || [];
      setCampaigns(list);
      setApprovedTests(Array.isArray(testsData) ? testsData : []);
      if (list.length > 0 && !selectedCampaignId) {
        setSelectedCampaignId(list[0].id);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load campaign workspace.');
    } finally {
      setLoading(false);
    }
  }, [base, selectedCampaignId]);

  const loadSelectedDetails = useCallback(async (cid: number) => {
    try {
      const [attRes, evRes, repRes] = await Promise.all([
        apiFetch(`${base}${cid}/attempts/`),
        apiFetch(`${base}${cid}/events/`),
        apiFetch(`${base}${cid}/report/`),
      ]);
      if (attRes.ok) {
        const attData = await attRes.json();
        setAttempts(Array.isArray(attData) ? attData : attData.results || []);
      }
      if (evRes.ok) {
        const evData = await evRes.json();
        setEvents(Array.isArray(evData) ? evData : evData.results || []);
      }
      if (repRes.ok) {
        setReport(await repRes.json());
      }
    } catch {
      // keep existing details if transient error
    }
  }, [base]);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  useEffect(() => {
    if (selectedCampaignId) {
      loadSelectedDetails(selectedCampaignId);
    } else {
      setAttempts([]);
      setEvents([]);
      setReport(null);
    }
  }, [selectedCampaignId, loadSelectedDetails]);

  useEffect(() => {
    if (!connectionCode) return;
    const token = getAccessToken();
    if (!token) return;
    const ws = new WebSocket(`${getWsBaseUrl()}/ws/project/${encodeURIComponent(connectionCode)}/?token=${encodeURIComponent(token)}`);
    ws.onmessage = event => {
      try {
        const msg = JSON.parse(event.data);
        if (typeof msg.type === 'string' && msg.type.startsWith('campaign.')) {
          loadWorkspace();
          if (selectedCampaignId && msg.campaign_id === selectedCampaignId) {
            loadSelectedDetails(selectedCampaignId);
          }
        }
      } catch {
        // ignore non-JSON frames
      }
    };
    return () => {
      ws.close();
    };
  }, [connectionCode, selectedCampaignId, loadWorkspace, loadSelectedDetails]);

  const toggleApproval = (id: number) => {
    setSelectedApprovalIds(prev =>
      prev.includes(id) ? prev.filter(item => item !== id) : [...prev, id]
    );
  };

  async function createCampaign(e: FormEvent) {
    e.preventDefault();
    if (!selectedApprovalIds.length) {
      setError('Select at least one approved regression test.');
      return;
    }
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const res = await apiFetch(base, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: name.trim(),
          objective: objective.trim(),
          environment: environment.trim() || 'development',
          strategy,
          max_total_attempts: maxTotal,
          max_attempts_per_test: maxPerTest,
          max_concurrency: maxConcurrency,
          max_duration_seconds: maxDuration,
          stop_on_failure: stopOnFailure,
          items: selectedApprovalIds.map(id => ({ approval_id: id, mandatory: true })),
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || JSON.stringify(data));
      setName('');
      setObjective('');
      setSelectedApprovalIds([]);
      setNotice(`Created campaign #${data.id} (${data.name}).`);
      await loadWorkspace();
      setSelectedCampaignId(data.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not create campaign.');
    } finally {
      setBusy(false);
    }
  }

  async function runAction(cid: number, action: 'validate' | 'start' | 'pause' | 'resume' | 'cancel' | 'emergency-stop') {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const res = await apiFetch(`${base}${cid}/${action}/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({}),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        const msg = data.detail || (Array.isArray(data.errors) ? data.errors.join(' ') : 'Action failed.');
        throw new Error(msg);
      }
      if (action === 'validate') {
        setNotice(data.valid ? 'Campaign configuration and safety checks passed.' : 'Validation reported issues.');
      } else {
        setNotice(`Campaign #${cid} updated: ${data.status}`);
      }
      await loadWorkspace();
      await loadSelectedDetails(cid);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Campaign action failed.');
    } finally {
      setBusy(false);
    }
  }

  const selected = campaigns.find(c => c.id === selectedCampaignId) || null;
  const activeCampaigns = campaigns.filter(c => !c.is_terminal);
  const historicalCampaigns = campaigns.filter(c => c.is_terminal);

  return (
    <div className="space-y-4 text-xs text-secondary">
      {/* Deterministic Engine Banner */}
      <section className="rounded-lg border border-line bg-panel p-3.5 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-ink flex items-center gap-2">
            <Activity className="h-4 w-4 text-tone-emerald" />
            Automated Testing Campaigns
          </h3>
          <p className="text-muted mt-0.5">
            Execution is governed by deterministic local policies and independent safety boundaries. No trained predictive ML model is active.
          </p>
        </div>
        <button type="button" className={btnCls} onClick={() => { loadWorkspace(); if (selectedCampaignId) loadSelectedDetails(selectedCampaignId); }}>
          <RefreshCw className="h-3.5 w-3.5" />
          <span>Refresh</span>
        </button>
      </section>

      {error && <p role="alert" className="rounded border border-rose-500/30 bg-rose-500/10 p-2.5 text-tone-rose">{error}</p>}
      {notice && <p role="status" className="rounded border border-emerald-500/30 bg-emerald-500/10 p-2.5 text-tone-emerald">{notice}</p>}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Left: Create Campaign + Campaign Lists */}
        <div className="lg:col-span-5 space-y-4">
          <form onSubmit={createCampaign} className="space-y-3 rounded-lg border border-line bg-panel p-4">
            <h4 className="font-semibold text-ink">New Testing Campaign</h4>
            <label className="block">Campaign name
              <input required className={inputCls} value={name} maxLength={150} onChange={e => setName(e.target.value)} placeholder="e.g. Staging Checkout Resilience" />
            </label>
            <label className="block">Objective
              <textarea rows={2} className={inputCls} value={objective} onChange={e => setObjective(e.target.value)} placeholder="Verify fallback and recovery behavior across approved regression tests." />
            </label>
            <div className="grid grid-cols-2 gap-2">
              <label className="block">Environment
                <input className={inputCls} value={environment} onChange={e => setEnvironment(e.target.value)} />
              </label>
              <label className="block">Strategy
                <select className={inputCls} value={strategy} onChange={e => setStrategy(e.target.value)}>
                  <option value="sequential">Sequential</option>
                  <option value="controlled_parallel">Controlled Parallel</option>
                  <option value="fixed_budget">Fixed-Budget Repetition</option>
                  <option value="stop_on_failure">Stop On Failure</option>
                  <option value="full_suite">Full Suite</option>
                </select>
              </label>
              <label className="block">Max total attempts
                <input type="number" min={1} max={100} className={inputCls} value={maxTotal} onChange={e => setMaxTotal(Number(e.target.value))} />
              </label>
              <label className="block">Max attempts / test
                <input type="number" min={1} max={20} className={inputCls} value={maxPerTest} onChange={e => setMaxPerTest(Number(e.target.value))} />
              </label>
              <label className="block">Max concurrency
                <input type="number" min={1} max={8} className={inputCls} value={maxConcurrency} onChange={e => setMaxConcurrency(Number(e.target.value))} />
              </label>
              <label className="block">Max duration (sec)
                <input type="number" min={10} max={7200} className={inputCls} value={maxDuration} onChange={e => setMaxDuration(Number(e.target.value))} />
              </label>
            </div>
            <label className="flex items-center gap-2 text-ink">
              <input type="checkbox" checked={stopOnFailure} onChange={e => setStopOnFailure(e.target.checked)} />
              <span>Stop campaign on assertion failure</span>
            </label>

            <div className="space-y-1.5">
              <div className="font-medium text-ink">Select approved tests ({selectedApprovalIds.length} selected)</div>
              {approvedTests.length === 0 ? (
                <p className="text-muted">No approved regression tests found yet. Approve a test under Chaos Injection or Requirements first.</p>
              ) : (
                <div className="max-h-40 overflow-y-auto space-y-1 rounded border border-line bg-canvas p-2">
                  {approvedTests.map(test => (
                    <label key={test.approval_id} className="flex items-start gap-2 cursor-pointer py-0.5">
                      <input
                        type="checkbox"
                        checked={selectedApprovalIds.includes(test.approval_id)}
                        onChange={() => toggleApproval(test.approval_id)}
                      />
                      <span className="min-w-0 flex-1">
                        <span className="font-mono text-ink block truncate">{test.test_id}</span>
                        <span className="text-[11px] text-muted block truncate">{test.assertion || `${test.source_kind} #${test.source_id}`}</span>
                      </span>
                    </label>
                  ))}
                </div>
              )}
            </div>

            <button type="submit" disabled={busy || !name.trim() || selectedApprovalIds.length === 0} className={btnCls}>
              Create campaign
            </button>
          </form>

          {/* Active & Historical Lists */}
          <div className="space-y-3 rounded-lg border border-line bg-panel p-4">
            <h4 className="font-semibold text-ink">Active & Draft Campaigns ({activeCampaigns.length})</h4>
            {loading ? <p>Loading campaigns…</p> : activeCampaigns.length === 0 ? (
              <p className="text-muted">No active campaigns.</p>
            ) : (
              <div className="space-y-1.5">
                {activeCampaigns.map(c => (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => setSelectedCampaignId(c.id)}
                    className={`w-full text-left rounded border p-2.5 cursor-pointer ${
                      selectedCampaignId === c.id ? 'border-accent bg-inset' : 'border-line bg-canvas hover:bg-inset/50'
                    }`}
                  >
                    <div className="flex justify-between items-center gap-2">
                      <strong className="text-ink truncate">#{c.id} · {c.name}</strong>
                      <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-panel border border-line text-ink">{c.status}</span>
                    </div>
                    <div className="mt-1 text-[11px] text-muted">
                      {c.strategy} · {c.environment} · {c.attempts_completed}/{c.max_total_attempts} attempts
                    </div>
                  </button>
                ))}
              </div>
            )}

            <h4 className="font-semibold text-ink pt-2 border-t border-line">Campaign History ({historicalCampaigns.length})</h4>
            {historicalCampaigns.length === 0 ? (
              <p className="text-muted">No completed or interrupted campaigns yet.</p>
            ) : (
              <div className="space-y-1.5 max-h-60 overflow-y-auto">
                {historicalCampaigns.map(c => (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => setSelectedCampaignId(c.id)}
                    className={`w-full text-left rounded border p-2.5 cursor-pointer ${
                      selectedCampaignId === c.id ? 'border-accent bg-inset' : 'border-line bg-canvas hover:bg-inset/50'
                    }`}
                  >
                    <div className="flex justify-between items-center gap-2">
                      <strong className="text-ink truncate">#{c.id} · {c.name}</strong>
                      <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-panel border border-line text-ink">{c.status}</span>
                    </div>
                    <div className="mt-1 text-[11px] text-muted">
                      Passed {c.passed_attempts} · Failed {c.failed_attempts} · Errors {c.error_attempts} · Cleanup: {c.cleanup_status}
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right: Campaign Monitoring, Controls, Attempts, Report */}
        <div className="lg:col-span-7 space-y-4">
          {!selected ? (
            <div className="rounded-lg border border-line bg-panel p-6 text-center text-muted">
              Select or create a testing campaign to inspect monitoring telemetry, controls, and deterministic reports.
            </div>
          ) : (
            <>
              <section className="space-y-3 rounded-lg border border-line bg-panel p-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <h4 className="text-sm font-semibold text-ink">#{selected.id} · {selected.name}</h4>
                    <p className="text-muted">{selected.objective || 'No objective specified.'}</p>
                  </div>
                  <span className="rounded border border-line bg-inset px-2 py-1 font-mono text-[11px] font-semibold text-ink">
                    {selected.status}
                  </span>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                  <div className="rounded border border-line bg-canvas p-2">
                    <div className="text-[10px] uppercase text-muted">Progress</div>
                    <div className="font-mono font-semibold text-ink">{selected.attempts_completed} / {selected.max_total_attempts}</div>
                  </div>
                  <div className="rounded border border-line bg-canvas p-2">
                    <div className="text-[10px] uppercase text-muted">Remaining budget</div>
                    <div className="font-mono font-semibold text-ink">{selected.remaining_budget}</div>
                  </div>
                  <div className="rounded border border-line bg-canvas p-2">
                    <div className="text-[10px] uppercase text-muted">Pass / Fail / Err</div>
                    <div className="font-mono font-semibold text-ink">
                      {selected.passed_attempts} / {selected.failed_attempts} / {selected.error_attempts}
                    </div>
                  </div>
                  <div className="rounded border border-line bg-canvas p-2">
                    <div className="text-[10px] uppercase text-muted">Cleanup status</div>
                    <div className="font-mono font-semibold text-ink">{selected.cleanup_status}</div>
                  </div>
                </div>

                {selected.stop_reason && (
                  <div className="rounded border border-line bg-inset p-2 text-ink">
                    <strong>Decision / Stop Reason:</strong> {selected.stop_reason}
                  </div>
                )}

                <div className="flex flex-wrap gap-2">
                  {selected.status === 'DRAFT' && (
                    <>
                      <button type="button" disabled={busy} className={btnCls} onClick={() => runAction(selected.id, 'validate')}>
                        <CheckCircle2 className="h-3.5 w-3.5 text-tone-cyan" /> Validate
                      </button>
                      <button type="button" disabled={busy} className={btnCls} onClick={() => runAction(selected.id, 'start')}>
                        <Play className="h-3.5 w-3.5 text-tone-emerald" /> Start Campaign
                      </button>
                    </>
                  )}
                  {(selected.status === 'RUNNING' || selected.status === 'QUEUED') && (
                    <button type="button" disabled={busy} className={btnCls} onClick={() => runAction(selected.id, 'pause')}>
                      <Pause className="h-3.5 w-3.5 text-tone-amber" /> Pause
                    </button>
                  )}
                  {selected.status === 'PAUSED' && (
                    <button type="button" disabled={busy} className={btnCls} onClick={() => runAction(selected.id, 'resume')}>
                      <Play className="h-3.5 w-3.5 text-tone-emerald" /> Resume
                    </button>
                  )}
                  {!selected.is_terminal && (
                    <>
                      <button type="button" disabled={busy} className={btnCls} onClick={() => runAction(selected.id, 'cancel')}>
                        <Square className="h-3.5 w-3.5 text-tone-rose" /> Cancel
                      </button>
                      <button type="button" disabled={busy} className={btnCls} onClick={() => runAction(selected.id, 'emergency-stop')}>
                        <ShieldAlert className="h-3.5 w-3.5 text-tone-rose" /> Emergency Stop
                      </button>
                    </>
                  )}
                </div>

                <div className="rounded border border-line bg-canvas p-2 font-mono text-[11px]">
                  <span className="text-muted">CLI runner: </span>
                  <code className="text-ink">noir campaign run {selected.id}</code>
                </div>
              </section>

              {/* Tests & Execution Attempts */}
              <section className="space-y-2 rounded-lg border border-line bg-panel p-4">
                <h4 className="font-semibold text-ink">Pinned Tests ({selected.items.length}) & Execution Attempts ({attempts.length})</h4>
                <div className="space-y-1.5">
                  {selected.items.map(item => (
                    <div key={item.id} className="rounded border border-line bg-canvas p-2 flex flex-wrap justify-between gap-2">
                      <div>
                        <span className="font-mono font-semibold text-ink">{item.test_id}</span>
                        <span className="ml-2 text-muted">rev {item.pinned_revision}</span>
                        {item.last_decision && <span className="ml-2 text-ink">· {item.last_decision}</span>}
                      </div>
                      <span className="font-mono text-[11px]">{item.status} ({item.attempts_completed}/{item.max_attempts})</span>
                    </div>
                  ))}
                </div>
                {attempts.length > 0 && (
                  <div className="max-h-56 overflow-y-auto space-y-1.5 pt-2">
                    {attempts.map(att => (
                      <div key={att.attempt_uid} className="rounded border border-line bg-inset p-2 space-y-0.5">
                        <div className="flex justify-between font-mono text-[11px] text-ink">
                          <span>{att.test_id} · attempt #{att.attempt_number}{att.infra_retry_number > 0 ? ` (retry ${att.infra_retry_number})` : ''}</span>
                          <span>{att.assertion_outcome || att.status} · {att.decision || '-'}</span>
                        </div>
                        {att.decision_reason && <p className="text-muted">{att.decision_reason}</p>}
                      </div>
                    ))}
                  </div>
                )}
              </section>

              {/* Deterministic Report */}
              {report && (
                <section className="space-y-2 rounded-lg border border-line bg-panel p-4">
                  <div className="flex items-center justify-between">
                    <h4 className="font-semibold text-ink flex items-center gap-1.5">
                      <FileText className="h-4 w-4 text-tone-cyan" />
                      Campaign Report · {report.final_outcome}
                    </h4>
                    <span className="font-mono text-[11px] text-muted">{report.engine_mode}</span>
                  </div>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-center">
                    <div className="rounded bg-canvas p-2"><div className="text-muted">Executed</div><strong className="text-ink">{report.summary.tests_executed} / {report.summary.tests_selected}</strong></div>
                    <div className="rounded bg-canvas p-2"><div className="text-muted">Not Executed</div><strong className="text-ink">{report.summary.tests_not_executed_count}</strong></div>
                    <div className="rounded bg-canvas p-2"><div className="text-muted">Assertion Fails</div><strong className="text-tone-rose">{report.summary.assertion_failures}</strong></div>
                    <div className="rounded bg-canvas p-2"><div className="text-muted">Infra Errors</div><strong className="text-tone-amber">{report.summary.infrastructure_failures}</strong></div>
                  </div>
                  {report.cleanup_outcomes.length > 0 && (
                    <div>
                      <strong className="text-ink">Cleanup outcomes:</strong>
                      <ul className="mt-1 space-y-1">
                        {report.cleanup_outcomes.map(cl => (
                          <li key={cl.fault_lease_id} className="font-mono text-[11px]">
                            Lease #{cl.fault_lease_id} ({cl.fault_type} on {cl.target}): {cl.status}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {report.remaining_uncertainties.length > 0 && (
                    <div className="rounded border border-amber-500/20 bg-amber-500/5 p-2">
                      <strong className="text-tone-amber flex items-center gap-1"><AlertTriangle className="h-3.5 w-3.5" /> Remaining uncertainties</strong>
                      <ul className="mt-1 list-disc list-inside text-secondary">
                        {report.remaining_uncertainties.map((u, idx) => <li key={idx}>{u}</li>)}
                      </ul>
                    </div>
                  )}
                </section>
              )}

              {/* Audit Events */}
              {events.length > 0 && (
                <details className="rounded-lg border border-line bg-panel p-3">
                  <summary className="cursor-pointer font-semibold text-ink">Audit & State Transitions ({events.length})</summary>
                  <div className="mt-2 max-h-48 overflow-y-auto space-y-1 font-mono text-[11px]">
                    {events.map(ev => (
                      <div key={ev.id} className="border-b border-line pb-1">
                        <span className="text-ink">[{ev.event_type}]</span>{' '}
                        {ev.from_status && ev.to_status && <span>{ev.from_status} → {ev.to_status} · </span>}
                        <span className="text-muted">{ev.reason}</span>
                      </div>
                    ))}
                  </div>
                </details>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
