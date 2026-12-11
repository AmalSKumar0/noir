import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, useSearchParams, Link } from 'react-router-dom';
import { motion } from 'motion/react';
import { 
  ArrowLeft, 
  FlaskConical, 
  BarChart3, 
  Layers, 
  Terminal, 
  Activity,
  Check,
  Copy,
  Calendar,
  Clock,
  ArrowUpRight
} from 'lucide-react';
import UserLayout from '../components/UserLayout';
import { Skeleton } from '../components/Skeleton';
import CaseHistory from '../components/CaseHistory';
import IntelligenceStatusPanel from '../components/IntelligenceStatusPanel';
import NoirLabWorkspace from '../components/NoirLabWorkspace';
import ModelRegistryWorkspace from '../components/ModelRegistryWorkspace';
import AnomalyWorkspace from '../components/AnomalyWorkspace';
import PullRequestTests from '../components/PullRequestTests';
import TelemetryWorkspace from '../components/TelemetryWorkspace';
import TestHistoryAnalytics, { TestRunItem } from '../components/TestHistoryAnalytics';
import { apiFetch, getApiBaseUrl } from '../utils/api';
import { checkAndRefreshToken } from '../utils/auth';

interface ProjectDetailData {
  id: number;
  connection_code: string;
  title: string;
  description: string;
  architecture: string;
  status: string;
}

export default function ProjectAnalyticsPage({ isCompanyView = false }: { isCompanyView?: boolean }) {
  const { projectId } = useParams<{ projectId: string }>();
  const navigate = useNavigate();
  const [, setSearchParams] = useSearchParams();
  const [isLoading, setIsLoading] = useState(true);
  const [project, setProject] = useState<ProjectDetailData | null>(null);
  const [testRuns, setTestRuns] = useState<TestRunItem[]>([]);
  const [reload, setReload] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const backLink = isCompanyView ? `/company/projects/${projectId}` : `/dashboard/projects/${projectId}`;
  const backLabel = "Back to Workspace";

  useEffect(() => {
    const fetchData = async () => {
      setError(null);
      setIsLoading(true);
      try {
        const token = await checkAndRefreshToken();
        const baseUrl = getApiBaseUrl();
        const headers = {
          'Content-Type': 'application/json',
          ...(token ? { 'Authorization': `Bearer ${token}` } : {})
        };

        const projRes = await apiFetch(`${baseUrl}/api/project/${projectId}/`, { headers });
        if (projRes.ok) {
          const pData = await projRes.json();
          setProject(pData);
        } else {
          throw new Error("Project unavailable");
        }

        const testRes = await apiFetch(`${baseUrl}/api/project/test-runs/?project_id=${projectId}`, { headers });
        if (testRes.ok) {
          const testData = await testRes.json();
          setTestRuns(testData);
        } else { throw new Error("Run history unavailable"); }
      } catch (err: any) {
        console.error(err);
        setError('Failed to load project analytics data.');
      } finally {
        setIsLoading(false);
      }
    };

    fetchData();
    window.addEventListener('noir_run_completed', fetchData);
    return () => {
      window.removeEventListener('noir_run_completed', fetchData);
    };
  }, [projectId, reload]);

  return (
    <UserLayout>
      <div className="space-y-3.5 pb-12">
        
        {/* Navigation Breadcrumb Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-line">
          <div>
            <div className="flex items-center gap-2 text-[11px] font-mono text-muted">
              <Link to="/dashboard" className="hover:text-secondary">Noir</Link>
              <span className="text-muted">/</span>
              <Link to="/dashboard/projects" className="hover:text-secondary">Workspaces</Link>
              <span className="text-muted">/</span>
              <Link to={backLink} className="hover:text-secondary truncate max-w-[150px]">{project?.title || 'Node'}</Link>
              <span className="text-muted">/</span>
              <span className="text-ink">Analytics</span>
            </div>
            <div className="flex items-center gap-2.5 mt-0.5">
              <h1 className="text-xl font-semibold tracking-tight text-ink flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-tone-violet" />
                <span>{project?.title} • Test History & Failure Logs</span>
              </h1>
              <span className="px-2 py-0.5 rounded text-[11px] font-mono bg-inset text-muted">
                {isLoading || error ? 'Run count unavailable' : `${testRuns.length} runs recorded`}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Link
              to={backLink}
              className="h-8 px-3 rounded-md bg-panel border border-line hover:bg-inset/80 text-secondary text-xs font-medium inline-flex items-center gap-1.5 transition-colors"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>{backLabel}</span>
            </Link>
          </div>
        </div>

        {isLoading ? (
          <div className="space-y-4">
            <div className="h-10 w-full bg-panel/60 rounded-md animate-pulse" />
            <div className="h-64 w-full bg-panel/60 rounded-lg animate-pulse" />
          </div>
        ) : error ? (
          <div className="py-12 text-center bg-panel border border-line rounded-lg p-6">
            <Activity className="w-8 h-8 text-rose-500/60 mx-auto mb-2" />
            <h3 className="text-sm font-semibold text-ink">Error Loading Analytics</h3>
            <p className="text-xs text-muted mt-1 max-w-[280px] mx-auto font-mono">{error}</p>
            <button onClick={() => setReload(n => n + 1)}>Retry</button>
          </div>
        ) : (
          <div className="space-y-3.5">
            {projectId && <IntelligenceStatusPanel key={`intel-${projectId}`} projectId={projectId} />}
            {projectId && <NoirLabWorkspace key={`lab-${projectId}`} projectId={projectId} />}
            {projectId && <ModelRegistryWorkspace key={`ml-${projectId}`} projectId={projectId} />}
            {projectId && <AnomalyWorkspace key={`anom-${projectId}`} projectId={projectId} />}
            {projectId && <TelemetryWorkspace key={`telemetry-${projectId}`} projectId={projectId} />}
            {projectId && <CaseHistory key={projectId} projectId={projectId} />}
            {projectId && <PullRequestTests key={`pull-requests-${projectId}`} projectId={projectId}
              analyticsPath={`${isCompanyView ? '/company' : '/dashboard'}/projects/${projectId}/analytics`} />}
            <TestHistoryAnalytics testRuns={testRuns} isLoading={isLoading} onOpenCases={id => setSearchParams({ caseRun: String(id) })} />
          </div>
        )}
      </div>
    </UserLayout>
  );
}
