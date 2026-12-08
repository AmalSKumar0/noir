import React, { useState } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import { 
  FlaskConical, 
  CheckCircle2, 
  XCircle, 
  AlertCircle, 
  Terminal, 
  Search, 
  Copy, 
  Check, 
  Download, 
  Clock, 
  Activity, 
  Filter, 
  TrendingUp, 
  X, 
  ChevronRight,
  ShieldAlert,
  BarChart3
} from 'lucide-react';

export interface TestRunItem {
  id: number;
  project: number;
  project_id: number;
  project_title: string;
  executor_id: number;
  executor_username: string;
  executor_email?: string;
  executor_first_name?: string;
  executor_last_name?: string;
  team_id: number | null;
  team_name: string | null;
  suite_name: string;
  series?: string;
  status: 'passed' | 'failed' | 'running' | 'error';
  command: string;
  total_tests: number;
  passed_tests: number;
  failed_tests: number;
  skipped_tests: number;
  duration_ms: number;
  logs: string;
  created_at: string;
}

interface TestHistoryAnalyticsProps {
  testRuns: TestRunItem[];
  isLoading?: boolean;
  onOpenCases?: (id: number) => void;
}

export default function TestHistoryAnalytics({ testRuns, isLoading = false, onOpenCases }: TestHistoryAnalyticsProps) {
  const [statusFilter, setStatusFilter] = useState<'all' | 'passed' | 'failed'>('all');
  const [developerFilter, setDeveloperFilter] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedRun, setSelectedRun] = useState<TestRunItem | null>(null);
  const [isCopied, setIsCopied] = useState(false);

  // Compute failure matrix & analytics
  const totalRuns = testRuns.length;
  const passedRuns = testRuns.filter(r => r.status === 'passed').length;
  const failedRuns = testRuns.filter(r => r.status === 'failed' || r.status === 'error').length;
  const passRate = totalRuns > 0 ? ((passedRuns / totalRuns) * 100).toFixed(1) : '0';
  const avgDurationMs = totalRuns > 0 ? Math.round(testRuns.reduce((acc, r) => acc + r.duration_ms, 0) / totalRuns) : 0;
  
  // Total individual failed tests across all runs
  const totalIndividualFailedTests = testRuns.reduce((acc, r) => acc + r.failed_tests, 0);

  // Extract unique developers for developer filter dropdown
  const uniqueDevelopers = Array.from(
    new Map(
      testRuns
        .filter(r => r.executor_id || r.executor_username)
        .map(r => [
          r.executor_id || r.executor_username,
          {
            id: String(r.executor_id || r.executor_username),
            username: r.executor_username,
            name: `${r.executor_first_name || ''} ${r.executor_last_name || ''}`.trim() || r.executor_username,
            email: r.executor_email
          }
        ])
    ).values()
  );

  // Filtered runs
  const filteredRuns = testRuns.filter((run) => {
    const matchesStatus = 
      statusFilter === 'all' ? true :
      statusFilter === 'passed' ? run.status === 'passed' :
      (run.status === 'failed' || run.status === 'error');

    const matchesDev = 
      developerFilter === 'all' ? true :
      String(run.executor_id) === developerFilter || run.executor_username === developerFilter;

    const query = searchQuery.toLowerCase();
    const matchesQuery = 
      !query ||
      run.suite_name.toLowerCase().includes(query) ||
      run.command.toLowerCase().includes(query) ||
      (run.project_title && run.project_title.toLowerCase().includes(query)) ||
      (run.executor_username && run.executor_username.toLowerCase().includes(query)) ||
      (run.executor_email && run.executor_email.toLowerCase().includes(query)) ||
      (run.executor_first_name && run.executor_first_name.toLowerCase().includes(query)) ||
      (run.executor_last_name && run.executor_last_name.toLowerCase().includes(query)) ||
      (run.logs && run.logs.toLowerCase().includes(query));

    return matchesStatus && matchesDev && matchesQuery;
  });

  const handleCopyLogs = (logs: string) => {
    navigator.clipboard.writeText(logs);
    setIsCopied(true);
    setTimeout(() => setIsCopied(false), 2000);
  };

  const handleDownloadLogs = (run: TestRunItem) => {
    const element = document.createElement("a");
    const file = new Blob([run.logs || 'No logs captured.'], {type: 'text/plain'});
    element.href = URL.createObjectURL(file);
    element.download = `noir-test-run-${run.id}-${run.status}.log`;
    document.body.appendChild(element);
    element.click();
    document.body.removeChild(element);
  };

  return (
    <div className="space-y-6">
      
      {/* Metrics & Analytics Matrix */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        {/* Total Runs Card */}
        <div className="bg-panel border border-line rounded-lg p-3 px-3.5 flex flex-col justify-between hover:border-line transition-colors">
          <div className="flex items-center justify-between text-muted mb-1">
            <span className="text-[10px] font-mono text-muted uppercase tracking-wider">Test Executions</span>
            <FlaskConical className="w-3.5 h-3.5 text-tone-violet" />
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-xl font-bold font-mono text-ink">{totalRuns}</span>
            <span className="text-[11px] text-muted font-mono">runs recorded</span>
          </div>
        </div>

        {/* Success Pass Rate Card */}
        <div className="bg-panel border border-line rounded-lg p-3 px-3.5 flex flex-col justify-between hover:border-line transition-colors">
          <div className="flex items-center justify-between text-muted mb-1">
            <span className="text-[10px] font-mono text-muted uppercase tracking-wider">Pass Rate</span>
            <TrendingUp className="w-3.5 h-3.5 text-tone-emerald" />
          </div>
          <div className="flex items-baseline gap-2">
            <span className={`text-xl font-bold font-mono ${Number(passRate) >= 80 ? 'text-tone-emerald' : 'text-tone-amber'}`}>
              {passRate}%
            </span>
            <span className="text-[11px] text-tone-emerald font-mono">{passedRuns} passed</span>
          </div>
        </div>

        {/* Failure Count Matrix Card */}
        <div className="bg-panel border border-line rounded-lg p-3 px-3.5 flex flex-col justify-between hover:border-line transition-colors">
          <div className="flex items-center justify-between text-muted mb-1">
            <span className="text-[10px] font-mono text-muted uppercase tracking-wider">Failed Workloads</span>
            <ShieldAlert className="w-3.5 h-3.5 text-tone-rose" />
          </div>
          <div className="flex items-baseline gap-2">
            <span className={`text-xl font-bold font-mono ${failedRuns > 0 ? 'text-tone-rose' : 'text-muted'}`}>
              {failedRuns}
            </span>
            <span className="text-[11px] text-tone-rose font-mono">{totalIndividualFailedTests} failed</span>
          </div>
        </div>

        {/* Avg Execution Latency */}
        <div className="bg-panel border border-line rounded-lg p-3 px-3.5 flex flex-col justify-between hover:border-line transition-colors">
          <div className="flex items-center justify-between text-muted mb-1">
            <span className="text-[10px] font-mono text-muted uppercase tracking-wider">Avg Latency</span>
            <Clock className="w-3.5 h-3.5 text-tone-blue" />
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-xl font-bold font-mono text-ink">
              {(avgDurationMs / 1000).toFixed(2)}s
            </span>
            <span className="text-[11px] text-muted font-mono">{avgDurationMs}ms</span>
          </div>
        </div>
      </div>

      {/* Main Execution Log & History Card */}
      <div className="bg-panel border border-line rounded-lg p-3.5 space-y-3">
        
        {/* Title & Filter Control Bar */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2.5 pb-2.5 border-b border-line">
          <div>
            <h2 className="text-xs font-semibold uppercase tracking-wider font-mono text-ink flex items-center gap-1.5">
              <BarChart3 className="w-3.5 h-3.5 text-tone-violet" />
              Test Execution Logs & Historical Analytics
            </h2>
            <p className="text-[11px] text-muted mt-0.5">
              Audit past containerized & CLI test runs, examine error stack traces, and inspect failure logs.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 w-full sm:w-auto">
            {/* Search Input */}
            <div className="relative flex-1 sm:w-44">
              <Search className="w-3 h-3 text-muted absolute left-2.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                placeholder="Filter logs or suite..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full h-7 bg-panel border border-line rounded-md pl-7 pr-2.5 text-[11px] text-ink placeholder:text-muted focus:outline-none focus:border-zinc-600 transition-colors font-mono"
              />
            </div>

            {/* Developer Filter Dropdown */}
            {uniqueDevelopers.length > 0 && (
              <select
                value={developerFilter}
                onChange={(e) => setDeveloperFilter(e.target.value)}
                className="h-7 bg-panel border border-line rounded-md px-2 text-[11px] text-secondary font-mono focus:outline-none focus:border-zinc-600 transition-colors"
              >
                <option value="all">All Devs ({uniqueDevelopers.length})</option>
                {uniqueDevelopers.map((dev) => (
                  <option key={dev.id} value={dev.id}>
                    {dev.name} (@{dev.username})
                  </option>
                ))}
              </select>
            )}

            {/* Status Filter Buttons */}
            <div className="flex items-center bg-panel border border-line rounded-md p-0.5 font-mono text-[10px]">
              <button
                onClick={() => setStatusFilter('all')}
                className={`px-2 py-0.5 rounded transition-colors cursor-pointer ${
                  statusFilter === 'all' ? 'bg-inset text-ink font-semibold' : 'text-muted hover:text-ink'
                }`}
              >
                ALL ({totalRuns})
              </button>
              <button
                onClick={() => setStatusFilter('passed')}
                className={`px-2 py-0.5 rounded transition-colors cursor-pointer ${
                  statusFilter === 'passed' ? 'bg-emerald-600/30 text-tone-emerald font-semibold' : 'text-muted hover:text-ink'
                }`}
              >
                PASSED ({passedRuns})
              </button>
              <button
                onClick={() => setStatusFilter('failed')}
                className={`px-2 py-0.5 rounded transition-colors cursor-pointer ${
                  statusFilter === 'failed' ? 'bg-rose-600/30 text-tone-rose font-semibold' : 'text-muted hover:text-ink'
                }`}
              >
                FAILED ({failedRuns})
              </button>
            </div>
          </div>
        </div>

        {/* Test Run Items List */}
        {isLoading ? (
          <div className="space-y-3 py-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-16 bg-white/5 rounded-2xl animate-pulse" />
            ))}
          </div>
        ) : filteredRuns.length === 0 ? (
          <div className="py-12 text-center bg-inset border border-line rounded-2xl p-6">
            <FlaskConical className="w-10 h-10 text-secondary mx-auto mb-3" />
            <h4 className="text-sm font-semibold text-secondary">No Test Runs Found</h4>
            <p className="text-xs text-secondary mt-1 max-w-[320px] mx-auto font-mono">
              {searchQuery || statusFilter !== 'all' || developerFilter !== 'all'
                ? 'No test execution runs match your selected filter criteria.'
                : 'Execute tests via "$ noir run" or "$ noir test" to record test runs in the backend.'}
            </p>
          </div>
        ) : (
          <div className="space-y-2">
            {filteredRuns.map((run) => {
              const isPassed = run.status === 'passed';
              const fullName = `${run.executor_first_name || ''} ${run.executor_last_name || ''}`.trim();
              return (
                <div
                  key={run.id}
                  className={`p-2.5 px-3 rounded-md border transition-colors flex flex-col md:flex-row justify-between items-start md:items-center gap-2.5 ${
                    isPassed 
                      ? 'bg-panel border-line hover:border-line'
                      : 'bg-rose-950/20 border-rose-600/30 hover:border-rose-600/50'
                  }`}
                >
                  <div className="space-y-1 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className={`inline-flex items-center gap-1 px-1.5 py-0.2 rounded text-[10px] font-mono uppercase ${
                        isPassed 
                          ? 'bg-emerald-500/10 border border-emerald-500/20 text-tone-emerald'
                          : 'bg-rose-500/10 border border-rose-500/20 text-tone-rose'
                      }`}>
                        {isPassed ? <CheckCircle2 className="w-2.5 h-2.5" /> : <XCircle className="w-2.5 h-2.5" />}
                        {run.status}
                      </span>
                      <span className="font-semibold text-ink text-xs font-mono">{run.suite_name}</span>
                      {run.project_title && (
                        <span className="text-[10px] font-mono text-muted bg-panel px-1.5 py-0.2 rounded border border-line">
                          {run.project_title}
                        </span>
                      )}
                      <span className="text-[10px] font-mono text-muted bg-panel px-1.5 py-0.2 rounded border border-line">
                        ${run.command}
                      </span>
                    </div>

                    <div className="flex flex-wrap items-center gap-3 text-[10px] font-mono text-muted">
                      <span>
                        Dev: <strong className="text-secondary">
                          {fullName ? `${fullName} (@${run.executor_username})` : (run.executor_username || 'CLI Agent')}
                        </strong>
                      </span>
                      {run.executor_email && <span className="text-muted">({run.executor_email})</span>}
                      {run.team_name && <span>Team: <strong className="text-muted">{run.team_name}</strong></span>}
                      <span>Logged: {new Date(run.created_at).toLocaleString()}</span>
                    </div>
                  </div>

                  <div className="flex items-center justify-between md:justify-end gap-4 w-full md:w-auto font-mono text-xs border-t md:border-t-0 pt-2 md:pt-0 border-line">
                    <div className="text-left md:text-right">
                      <div className="flex items-center gap-1.5 text-[11px]">
                        <span className="text-tone-emerald font-semibold">{run.passed_tests} passed</span>
                        {run.failed_tests > 0 && <span className="text-tone-rose font-semibold">{run.failed_tests} failed</span>}
                      </div>
                      <span className="text-[10px] text-muted">Duration: {(run.duration_ms / 1000).toFixed(2)}s</span>
                    </div>

                    <button
                      type="button"
                      onClick={() => setSelectedRun(run)}
                      className={`h-6 px-2 rounded border text-[11px] font-mono font-medium flex items-center gap-1 transition-colors cursor-pointer ${
                        isPassed 
                          ? 'bg-inset hover:bg-zinc-700 border-line text-secondary'
                          : 'bg-rose-500/20 hover:bg-rose-500/30 border-rose-500/40 text-tone-rose'
                      }`}
                    >
                      <Terminal className="w-3 h-3" />
                      <span>Logs</span>
                      <ChevronRight className="w-2.5 h-2.5 opacity-60" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Terminal Log Output Drawer Modal */}
      <AnimatePresence>
        {selectedRun && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-md">
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 10 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 10 }}
              className="bg-panel border border-line rounded-[2rem] w-full max-w-4xl max-h-[85vh] flex flex-col shadow-2xl overflow-hidden"
            >
              {/* Modal Header */}
              <div className="p-6 border-b border-line flex items-center justify-between bg-inset">
                <div className="space-y-1">
                  <div className="flex items-center gap-3">
                    <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold font-mono uppercase tracking-wider border ${
                      selectedRun.status === 'passed' 
                        ? 'bg-emerald-500/10 border-emerald-500/30 text-tone-emerald'
                        : 'bg-rose-500/10 border-rose-500/30 text-tone-rose'
                    }`}>
                      {selectedRun.status}
                    </span>
                    <h3 className="text-lg font-bold font-mono text-ink">
                      {selectedRun.suite_name} (Run #{selectedRun.id})
                    </h3>
                  </div>
                  {selectedRun.series && onOpenCases && <button type="button" className="text-xs text-accent underline"
                    onClick={() => { onOpenCases(selectedRun.id); setSelectedRun(null); }}>View individual test results</button>}
                  <p className="text-xs font-mono text-secondary">
                    Executed: <span className="text-tone-violet">${selectedRun.command}</span> • Duration: {(selectedRun.duration_ms / 1000).toFixed(2)}s
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    onClick={() => handleCopyLogs(selectedRun.logs)}
                    className="p-2 rounded-xl bg-white/5 hover:bg-white/10 border border-line text-secondary hover:text-ink text-xs font-mono flex items-center gap-1.5 transition-all cursor-pointer"
                    title="Copy full logs"
                  >
                    {isCopied ? <Check className="w-4 h-4 text-tone-emerald" /> : <Copy className="w-4 h-4" />}
                    <span className="hidden sm:inline">{isCopied ? 'Copied' : 'Copy'}</span>
                  </button>

                  <button
                    onClick={() => handleDownloadLogs(selectedRun)}
                    className="p-2 rounded-xl bg-white/5 hover:bg-white/10 border border-line text-secondary hover:text-ink text-xs font-mono flex items-center gap-1.5 transition-all cursor-pointer"
                    title="Download log file"
                  >
                    <Download className="w-4 h-4" />
                    <span className="hidden sm:inline">Download</span>
                  </button>

                  <button
                    onClick={() => setSelectedRun(null)}
                    className="p-2 rounded-xl bg-white/5 hover:bg-white/10 border border-line text-secondary hover:text-ink transition-all cursor-pointer ml-2"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
              </div>

              {/* Failure Banner if failed */}
              {selectedRun.status === 'failed' && (
                <div className="bg-rose-950/50 border-b border-rose-500/20 px-6 py-3 flex items-center gap-3 text-xs text-tone-rose font-mono">
                  <AlertCircle className="w-4 h-4 text-tone-rose shrink-0" />
                  <span>Test suite execution failed with non-zero exit code. Review traceback logs below.</span>
                </div>
              )}

              {/* Terminal Log Output Body */}
              <div className="p-6 bg-inset overflow-y-auto font-mono text-xs text-secondary flex-1 space-y-1 scrollbar-thin scrollbar-thumb-white/10 selection:bg-violet-500/30 selection:text-ink">
                {selectedRun.logs ? (
                  selectedRun.logs.split('\n').map((line, i) => (
                    <div key={i} className="flex items-start gap-3 hover:bg-white/5 px-1 py-0.5 rounded">
                      <span className="text-secondary select-none min-w-[30px] text-right font-mono text-[10px]">
                        {i + 1}
                      </span>
                      <span className={
                        line.includes('FAILED') || line.includes('Error') || line.includes('Traceback') || line.includes('FAIL')
                          ? 'text-tone-rose font-semibold'
                          : line.includes('PASSED') || line.includes('OK') || line.includes('SUCCESS')
                          ? 'text-tone-emerald font-semibold'
                          : 'text-secondary'
                      }>
                        {line}
                      </span>
                    </div>
                  ))
                ) : (
                  <div className="py-12 text-center text-secondary font-mono">
                    No log output buffer recorded for this test execution run.
                  </div>
                )}
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

    </div>
  );
}
