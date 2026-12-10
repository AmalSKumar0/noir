import { useCallback, useEffect, useState } from 'react';
import { AlertTriangle, Check, RefreshCw } from 'lucide-react';
import { apiFetch } from '../utils/api';

interface AnomalyEventItem {
  id: number;
  test_id: string;
  environment: string;
  status: string;
  detection_method: string;
  anomaly_type: string;
  severity_score: number;
  severity_label: string;
  expected_during_fault: boolean;
  occurrence_count: number;
  last_seen_at: string;
}

export default function AnomalyWorkspace({ projectId }: { projectId: string }) {
  const [events, setEvents] = useState<AnomalyEventItem[]>([]);
  const [baselineCount, setBaselineCount] = useState(0);
  const [loading, setLoading] = useState(true);

  const loadAnomalies = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiFetch(`/api/project/${projectId}/ml/anomalies/`);
      if (res.ok) {
        const data = await res.json();
        setEvents(Array.isArray(data?.events) ? data.events : []);
        setBaselineCount(Array.isArray(data?.baselines) ? data.baselines.length : 0);
      }
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    loadAnomalies();
  }, [loadAnomalies]);

  const handleAction = async (eventId: number, action: 'acknowledge' | 'resolve' | 'dismiss') => {
    const res = await apiFetch(`/api/project/${projectId}/ml/anomalies/${eventId}/action/`, {
      method: 'POST',
      body: JSON.stringify({ action }),
    });
    if (res.ok) {
      await loadAnomalies();
    }
  };

  return (
    <section className="bg-panel border border-line rounded-lg p-4 space-y-3">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-400" />
          <h2 className="text-sm font-semibold text-ink">Noir-Detect Behavioral Anomaly Signals</h2>
          <span className="px-2 py-0.5 rounded text-[11px] font-mono bg-inset text-muted">
            {baselineCount} baselines · {events.length} events
          </span>
        </div>
        <button
          type="button"
          onClick={loadAnomalies}
          className="h-7 px-2 rounded bg-inset hover:bg-inset/80 border border-line text-xs text-secondary inline-flex items-center"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      <p className="text-[11px] font-mono text-muted">
        Anomaly severity [0.00–1.00] measures behavioral deviation from contextual normal baselines and never alters pass/fail test assertions.
      </p>

      {events.length === 0 ? (
        <div className="text-xs font-mono text-muted bg-inset/60 rounded p-3">
          No unexpected behavioral anomalies recorded.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-line text-muted font-mono">
                <th className="py-1.5 pr-3">Test</th>
                <th className="py-1.5 pr-3">Type / Method</th>
                <th className="py-1.5 pr-3">Severity Score</th>
                <th className="py-1.5 pr-3">Status</th>
                <th className="py-1.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line/60 font-mono">
              {events.map((ev) => (
                <tr key={ev.id}>
                  <td className="py-1.5 pr-3 text-ink">{ev.test_id}</td>
                  <td className="py-1.5 pr-3 text-secondary">
                    {ev.anomaly_type} ({ev.detection_method})
                  </td>
                  <td className="py-1.5 pr-3">
                    {ev.severity_score.toFixed(3)} ({ev.severity_label})
                  </td>
                  <td className="py-1.5 pr-3">{ev.status}</td>
                  <td className="py-1.5 space-x-1">
                    {ev.status === 'DETECTED' || ev.status === 'ONGOING' ? (
                      <>
                        <button
                          type="button"
                          onClick={() => handleAction(ev.id, 'acknowledge')}
                          className="px-2 py-0.5 rounded bg-inset border border-line text-secondary hover:text-ink"
                        >
                          Ack
                        </button>
                        <button
                          type="button"
                          onClick={() => handleAction(ev.id, 'resolve')}
                          className="px-2 py-0.5 rounded bg-inset border border-line text-emerald-400 inline-flex items-center gap-0.5"
                        >
                          <Check className="w-3 h-3" /> Resolve
                        </button>
                      </>
                    ) : (
                      <span className="text-muted">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
