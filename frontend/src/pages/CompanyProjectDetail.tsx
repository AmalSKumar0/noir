import RequirementsWorkspace from '../components/RequirementsWorkspace';
import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { motion } from 'motion/react';
import { 
  ArrowLeft, 
  Check, 
  Copy, 
  Layers, 
  Settings, 
  Calendar, 
  Clock,
  Sparkles,
  Terminal,
  Activity,
  Cpu,
  Laptop,
  Package,
  Code,
  Globe,
  Building2,
  FlaskConical,
  CheckCircle2,
  XCircle,
  AlertCircle,
  BarChart3,
  Info,
  Zap,
  Boxes
} from 'lucide-react';
import UserLayout from '../components/UserLayout';
import { Skeleton } from '../components/Skeleton';
import LiveStreamTerminal from '../components/LiveStreamTerminal';
import TestHistoryAnalytics from '../components/TestHistoryAnalytics';
import FaultInjectionPanel from '../components/FaultInjectionPanel';
import CampaignWorkspace from '../components/CampaignWorkspace';
import { apiFetch, getApiBaseUrl } from '../utils/api';
import { checkAndRefreshToken } from '../utils/auth';

export interface DockerContainerData {
  id: string;
  name: string;
  service: string;
  image: string;
  status: string;
  ports?: string[];
  source?: string;
}

interface FrameworkData {
  id: number;
  name: string;
  language: string;
  supported: boolean;
}

interface ProfileData {
  framework: FrameworkData | null;
  runtime_version: string;
  package_manager: string;
  operating_system: string;
  detected_at: string;
  docker_containers?: DockerContainerData[];
}

interface ProjectDetailData {
  id: number;
  connection_code: string;
  owner: {
    id: number;
    username: string;
  };
  title: string;
  description: string;
  architecture: string;
  visibility: string;
  analysis_mode: string;
  status: string;
  profile: ProfileData | null;
  created_at: string;
  updated_at: string;
}

interface TestRunItem {
  id: number;
  project: number;
  project_id: number;
  project_title: string;
  executor_id: number;
  executor_username: string;
  executor_email: string;
  executor_first_name: string;
  executor_last_name: string;
  team_id: number | null;
  team_name: string | null;
  suite_name: string;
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


export default function CompanyProjectDetail() {
  const { projectId } = useParams<{ projectId: string }>();
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(true);
  const [project, setProject] = useState<ProjectDetailData | null>(null);
  const [testRuns, setTestRuns] = useState<TestRunItem[]>([]);
  const [isCopied, setIsCopied] = useState(false);
  const [activeTab, setActiveTab] = useState<'monitoring' | 'specs' | 'faults' | 'requirements' | 'campaigns'>('monitoring');
  const [error, setError] = useState<string | null>(null);

  const fetchProjectDetails = async () => {
    try {
      const token = await checkAndRefreshToken();
      const baseUrl = getApiBaseUrl();
      const headers = {
        'Content-Type': 'application/json',
        ...(token ? { 'Authorization': `Bearer ${token}` } : {})
      };
      
      const response = await apiFetch(`${baseUrl}/api/project/${projectId}/`, {
        method: 'GET',
        headers
      });

      if (response.ok) {
        const data = await response.json();
        setProject(data);
      } else {
        const savedProjects = localStorage.getItem('noir_user_projects');
        if (savedProjects) {
          const list = JSON.parse(savedProjects);
          const found = list.find((p: any) => String(p.id) === String(projectId));
          if (found) {
            setProject({
              id: Number(found.id.replace('prj-', '')),
              connection_code: found.connectionCode || 'NR-COMP-8F93A',
              owner: {
                id: 9,
                username: 'CompanyAdmin'
              },
              title: found.name,
              description: 'Company Telemetry Node Workspace.',
              architecture: 'monolith',
              visibility: 'private',
              analysis_mode: 'manual',
              status: found.status,
              profile: {
                framework: {
                  id: 1,
                  name: 'Django',
                  language: 'Python',
                  supported: true
                },
                runtime_version: '3.14.3',
                package_manager: 'uv',
                operating_system: 'Linux Enterprise',
                detected_at: new Date().toISOString()
              },
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString()
            });
          }
        }
      }

      // Fetch test execution runs for this specific project
      const testRes = await apiFetch(`${baseUrl}/api/project/test-runs/?project_id=${projectId}`, { headers });
      if (testRes.ok) {
        const testData = await testRes.json();
        setTestRuns(testData);
      }

    } catch (err) {
      console.error(err);
      setError('Failed to load company project details.');
    } finally {
      setIsLoading(false);
    }
  };


  useEffect(() => {
    fetchProjectDetails();
    const handleRunCompleted = () => {
      fetchProjectDetails();
    };
    window.addEventListener('noir_run_completed', handleRunCompleted);
    return () => {
      window.removeEventListener('noir_run_completed', handleRunCompleted);
    };
  }, [projectId]);

  const handleCopy = () => {
    if (project?.connection_code) {
      navigator.clipboard.writeText(project.connection_code);
      setIsCopied(true);
      setTimeout(() => setIsCopied(false), 2000);
    }
  };

  return (
    <UserLayout>
      <div className="max-w-6xl mx-auto mt-6 md:mt-10 px-4 md:px-8 pb-24 text-ink">
        {/* Back Link */}
        <Link 
          to="/company/projects" 
          className="inline-flex items-center gap-2 text-secondary hover:text-ink text-xs font-mono uppercase tracking-widest transition-colors mb-8 cursor-pointer"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Company Projects
        </Link>

        {isLoading ? (
          <div className="space-y-8">
            <div className="flex justify-between items-start">
              <div className="space-y-2 w-1/2">
                <Skeleton className="w-full h-10 rounded-xl bg-white/5" />
                <Skeleton className="w-1/3 h-4 rounded-xl bg-white/5" />
              </div>
              <Skeleton className="w-24 h-8 rounded-full bg-white/5" />
            </div>
            <Skeleton className="w-full h-64 rounded-[2rem] bg-white/5" />
          </div>
        ) : error || !project ? (
          <div className="py-16 text-center bg-white/5 border border-line rounded-[2rem] p-6">
            <Activity className="w-12 h-12 text-rose-500/50 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-ink">Error Loading Project</h3>
            <p className="text-xs text-secondary mt-1 max-w-[280px] mx-auto font-mono">
              {error || 'The requested company project could not be found or retrieved.'}
            </p>
          </div>
        ) : (
          <motion.div 
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            className="space-y-8"
          >
            {/* Header Area */}
            <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-6 pb-6 border-b border-line">
              <div>
                <div className="flex items-center gap-3">
                  <h1 className="text-3xl md:text-4xl font-bold tracking-tight">
                    {project.title}
                  </h1>
                  <span className={`px-2.5 py-0.5 rounded-full text-[9px] font-mono uppercase tracking-widest border ${
                    project.status === 'active' 
                      ? 'bg-emerald-500/10 border-emerald-500/20 text-tone-emerald'
                      : 'bg-stone-500/10 border-line text-secondary'
                  }`}>
                    {project.status}
                  </span>
                </div>
                <p className="text-sm text-secondary mt-1 font-light">{project.description || 'No description provided.'}</p>
              </div>
              
              <div className="flex items-center gap-3 bg-white/5 border border-line rounded-2xl p-3.5 w-full md:w-auto">
                <div>
                  <p className="text-[9px] font-mono text-secondary uppercase tracking-widest">Connection Code</p>
                  <p className="font-mono text-sm text-tone-violet font-bold tracking-wider mt-0.5">{project.connection_code}</p>
                </div>
                <button
                  type="button"
                  onClick={handleCopy}
                  className="ml-auto p-2 rounded-xl bg-white/5 hover:bg-white/10 border border-line text-secondary hover:text-ink transition-all cursor-pointer"
                  title="Copy connection code"
                >
                  {isCopied ? <Check className="w-4 h-4 text-tone-emerald" /> : <Copy className="w-4 h-4" />}
                </button>
              </div>
            </div>

            {/* Sub-Page Navigation Tabs */}
            <div className="flex flex-wrap items-center gap-3 border-b border-line pb-4 font-mono text-xs">
              <button
                type="button"
                onClick={() => setActiveTab('monitoring')}
                className={`px-4 py-2 rounded-xl font-bold transition-all flex items-center gap-2 cursor-pointer ${
                  activeTab === 'monitoring'
                    ? 'bg-violet-600 text-white shadow-lg shadow-violet-900/30'
                    : 'bg-white/5 hover:bg-white/10 border border-line text-secondary hover:text-ink'
                }`}
              >
                <Activity className="w-4 h-4 text-tone-emerald" />
                Live Telemetry Monitoring
                <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
              </button>

              <button
                type="button"
                onClick={() => setActiveTab('specs')}
                className={`px-4 py-2 rounded-xl font-bold transition-all flex items-center gap-2 cursor-pointer ${
                  activeTab === 'specs'
                    ? 'bg-violet-600 text-white shadow-lg shadow-violet-900/30'
                    : 'bg-white/5 hover:bg-white/10 border border-line text-secondary hover:text-ink'
                }`}
              >
                <Cpu className="w-4 h-4 text-tone-violet" />
                System Stack & Specs
              </button>

              <button
                type="button"
                onClick={() => setActiveTab('faults')}
                className={`px-4 py-2 rounded-xl font-bold transition-all flex items-center gap-2 cursor-pointer ${
                  activeTab === 'faults'
                    ? 'bg-violet-600 text-white shadow-lg shadow-violet-900/30'
                    : 'bg-white/5 hover:bg-white/10 border border-line text-secondary hover:text-ink'
                }`}
              >
                <Zap className="w-4 h-4 text-tone-amber" />
                Manual Fault Injection
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('requirements')}
                className={`px-4 py-2 rounded-xl font-bold transition-all flex items-center gap-2 cursor-pointer ${
                  activeTab === 'requirements'
                    ? 'bg-violet-600 text-white shadow-lg shadow-violet-900/30'
                    : 'bg-white/5 hover:bg-white/10 border border-line text-secondary hover:text-ink'
                }`}
              >
                Requirements
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('campaigns')}
                className={`px-4 py-2 rounded-xl font-bold transition-all flex items-center gap-2 cursor-pointer ${
                  activeTab === 'campaigns'
                    ? 'bg-violet-600 text-white shadow-lg shadow-violet-900/30'
                    : 'bg-white/5 hover:bg-white/10 border border-line text-secondary hover:text-ink'
                }`}
              >
                Campaigns
              </button>

              <Link
                to={`/company/projects/${projectId}/analytics`}
                className="px-4 py-2 rounded-xl bg-white/5 hover:bg-white/10 border border-line text-secondary hover:text-ink transition-all flex items-center gap-2 cursor-pointer"
              >
                <BarChart3 className="w-4 h-4 text-tone-violet" />
                Test Analytics & Failure Logs
                <span className="bg-violet-500/20 text-tone-violet text-[10px] px-2 py-0.5 rounded-full border border-violet-500/30 font-bold">
                  {testRuns.length}
                </span>
              </Link>
            </div>

            {/* DEFAULT TAB: LIVE MONITORING */}
            {activeTab === 'requirements' && <RequirementsWorkspace key={project.id} projectId={project.id} />}
            {activeTab === 'campaigns' && <CampaignWorkspace key={`campaigns-${project.id}`} projectId={project.id} connectionCode={project.connection_code} />}
            {activeTab === 'monitoring' && (
              <div className="space-y-8">
                {/* Real-time Telemetry & Container Stream Terminal */}
                <LiveStreamTerminal connectionCode={project.connection_code} onRunEnd={fetchProjectDetails} />

                {/* Bottom Section: Minor Details of Project */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-4 border-t border-line">
                  
                  {/* Card 1: Connection & Agent Quick Run */}
                  <div className="bg-white/5 border border-line rounded-[2rem] p-6 backdrop-blur-md space-y-4">
                    <h3 className="text-xs font-bold font-mono uppercase tracking-widest text-tone-violet flex items-center gap-2">
                      <Terminal className="w-4 h-4" />
                      Company Agent Link
                    </h3>
                    <div className="bg-inset border border-line rounded-xl p-3 font-mono text-[11px] text-secondary space-y-1">
                      <div className="text-secondary"># Run container & stream telemetry</div>
                      <div className="text-tone-emerald font-bold">$ noir run</div>
                      <div className="text-secondary pt-1"># Connect workspace</div>
                      <div className="text-tone-violet">$ noir connect {project.connection_code}</div>
                    </div>
                  </div>

                  {/* Card 2: Company Scanned Stack */}
                  <div className="bg-white/5 border border-line rounded-[2rem] p-6 backdrop-blur-md space-y-4">
                    <h3 className="text-xs font-bold font-mono uppercase tracking-widest text-tone-violet flex items-center gap-2">
                      <Cpu className="w-4 h-4" />
                      Runtime Environment
                    </h3>
                    {project.profile ? (
                      <div className="space-y-2 font-mono text-xs">
                        <div className="flex justify-between items-center py-1 border-b border-line">
                          <span className="text-secondary">Language</span>
                          <span className="text-ink font-semibold">{project.profile.framework?.language || 'Python / Node'}</span>
                        </div>
                        <div className="flex justify-between items-center py-1 border-b border-line">
                          <span className="text-secondary">Framework</span>
                          <span className="text-ink font-semibold">{project.profile.framework?.name || 'Custom'}</span>
                        </div>
                        <div className="flex justify-between items-center py-1 border-b border-line">
                          <span className="text-secondary">Package Mgr</span>
                          <span className="text-tone-violet uppercase">{project.profile.package_manager || 'pip/npm'}</span>
                        </div>
                        <div className="flex justify-between items-center py-1">
                          <span className="text-secondary">Containers</span>
                          <span className="text-tone-cyan font-semibold flex items-center gap-1.5">
                            <Boxes className="w-3.5 h-3.5 text-tone-cyan" />
                            {project.profile.docker_containers?.length || 0} Detected
                          </span>
                        </div>
                      </div>
                    ) : (
                      <p className="text-xs font-mono text-secondary py-2">No runtime scanned yet. Run <code className="text-tone-violet">noir connect</code>.</p>
                    )}
                  </div>

                  {/* Card 3: Project Specifications */}
                  <div className="bg-white/5 border border-line rounded-[2rem] p-6 backdrop-blur-md space-y-4">
                    <h3 className="text-xs font-bold font-mono uppercase tracking-widest text-tone-violet flex items-center gap-2">
                      <Info className="w-4 h-4" />
                      Project Specifications
                    </h3>
                    <div className="space-y-2 font-mono text-xs">
                      <div className="flex justify-between items-center py-1 border-b border-line">
                        <span className="text-secondary">Architecture</span>
                        <span className="text-ink font-semibold uppercase">{project.architecture}</span>
                      </div>
                      <div className="flex justify-between items-center py-1 border-b border-line">
                        <span className="text-secondary">Analysis Mode</span>
                        <span className="text-ink font-semibold uppercase">{project.analysis_mode}</span>
                      </div>
                      <div className="flex justify-between items-center py-1">
                        <span className="text-secondary">Created</span>
                        <span className="text-secondary">{new Date(project.created_at).toLocaleDateString()}</span>
                      </div>
                    </div>
                  </div>

                </div>
              </div>
            )}

            {/* OPTIONAL TAB 2: SYSTEM STACK & SPECS */}
            {activeTab === 'specs' && (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                
                {/* Left & Middle Column: Stack Profiler & Guide */}
                <div className="lg:col-span-2 space-y-6">
                  
                  {/* Auto Detected System Profile Card */}
                  <div className="relative overflow-hidden bg-white/5 border border-line rounded-[2.5rem] p-6 md:p-8 backdrop-blur-md shadow-lg">
                    <div className="flex items-center justify-between mb-6">
                      <h2 className="text-xl font-bold flex items-center gap-2">
                        <Cpu className="w-5 h-5 text-tone-violet" />
                        Company Runtime Stack
                      </h2>
                      {project.profile && (
                        <span className="flex items-center gap-1.5 text-[10px] font-mono text-tone-emerald">
                          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-ping" />
                          SYNCED
                        </span>
                      )}
                    </div>

                    {project.profile ? (
                      <div className="grid grid-cols-2 sm:grid-cols-3 gap-6">
                        <div className="p-4 rounded-2xl bg-white/5 border border-line hover:border-violet-500/20 transition-all">
                          <p className="text-[9px] font-mono text-secondary uppercase tracking-widest mb-1.5">Language</p>
                          <div className="flex items-center gap-2">
                            <Code className="w-4 h-4 text-tone-violet" />
                            <span className="text-sm font-semibold">{project.profile.framework?.language || 'Unknown'}</span>
                          </div>
                        </div>

                        <div className="p-4 rounded-2xl bg-white/5 border border-line hover:border-violet-500/20 transition-all">
                          <p className="text-[9px] font-mono text-secondary uppercase tracking-widest mb-1.5">Framework</p>
                          <div className="flex items-center gap-2">
                            <Globe className="w-4 h-4 text-tone-violet" />
                            <span className="text-sm font-semibold">{project.profile.framework?.name || 'Vanilla'}</span>
                          </div>
                        </div>

                        <div className="p-4 rounded-2xl bg-white/5 border border-line hover:border-violet-500/20 transition-all">
                          <p className="text-[9px] font-mono text-secondary uppercase tracking-widest mb-1.5">Runtime Version</p>
                          <div className="flex items-center gap-2">
                            <Cpu className="w-4 h-4 text-tone-violet" />
                            <span className="text-sm font-mono font-semibold">{project.profile.runtime_version}</span>
                          </div>
                        </div>

                        <div className="p-4 rounded-2xl bg-white/5 border border-line hover:border-violet-500/20 transition-all">
                          <p className="text-[9px] font-mono text-secondary uppercase tracking-widest mb-1.5">Package Manager</p>
                          <div className="flex items-center gap-2">
                            <Package className="w-4 h-4 text-tone-violet" />
                            <span className="text-sm font-semibold uppercase font-mono">{project.profile.package_manager}</span>
                          </div>
                        </div>

                        <div className="p-4 rounded-2xl bg-white/5 border border-line hover:border-violet-500/20 transition-all">
                          <p className="text-[9px] font-mono text-secondary uppercase tracking-widest mb-1.5">Operating System</p>
                          <div className="flex items-center gap-2">
                            <Laptop className="w-4 h-4 text-tone-violet" />
                            <span className="text-sm font-semibold">{project.profile.operating_system}</span>
                          </div>
                        </div>

                        <div className="p-4 rounded-2xl bg-white/5 border border-line hover:border-violet-500/20 transition-all col-span-2 sm:col-span-1">
                          <p className="text-[9px] font-mono text-secondary uppercase tracking-widest mb-1.5">Profile Scanned</p>
                          <div className="flex items-center gap-2">
                            <Clock className="w-4 h-4 text-tone-violet" />
                            <span className="text-xs font-mono">{new Date(project.profile.detected_at).toLocaleDateString()}</span>
                          </div>
                        </div>
                      </div>
                    ) : (
                      <div className="py-8 flex flex-col items-center justify-center text-center bg-inset border border-line rounded-2xl p-6">
                        <Sparkles className="w-8 h-8 text-secondary mb-3 animate-pulse" />
                        <h4 className="text-sm font-semibold text-secondary">No runtime profile detected</h4>
                        <p className="text-xs text-secondary mt-1 max-w-[340px]">
                          Deploy company CLI daemon to stream telemetry profiles into this workspace node.
                        </p>
                      </div>
                    )}
                  </div>

                  {/* Docker Containers & Microservices Section */}
                  <div className="relative overflow-hidden bg-white/5 border border-line rounded-[2.5rem] p-6 md:p-8 backdrop-blur-md shadow-lg space-y-6">
                    <div className="flex items-center justify-between">
                      <h2 className="text-xl font-bold flex items-center gap-2">
                        <Boxes className="w-5 h-5 text-tone-cyan" />
                        Docker Containers & Microservices
                      </h2>
                      {project.profile?.docker_containers && project.profile.docker_containers.length > 0 ? (
                        <span className="flex items-center gap-1.5 text-[10px] font-mono text-tone-cyan bg-cyan-500/10 border border-cyan-500/20 px-2.5 py-1 rounded-full">
                          <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-ping" />
                          {project.profile.docker_containers.length} DETECTED
                        </span>
                      ) : (
                        <span className="text-[10px] font-mono text-secondary">
                          0 DETECTED
                        </span>
                      )}
                    </div>

                    {project.profile?.docker_containers && project.profile.docker_containers.length > 0 ? (
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {project.profile.docker_containers.map((c, idx) => {
                          const isRunning = c.status?.toLowerCase() === 'running';
                          const isDefined = c.status?.toLowerCase() === 'defined';
                          return (
                            <div
                              key={c.id && c.id !== '-' ? c.id : `${c.name}-${idx}`}
                              className="p-5 rounded-2xl bg-inset border border-line hover:border-cyan-500/30 transition-all space-y-3"
                            >
                              <div className="flex items-center justify-between">
                                <div className="flex items-center gap-2">
                                  <span
                                    className={`w-2 h-2 rounded-full ${
                                      isRunning
                                        ? 'bg-emerald-400 animate-pulse'
                                        : isDefined
                                        ? 'bg-amber-400'
                                        : 'bg-stone-500'
                                    }`}
                                  />
                                  <span className="text-sm font-bold text-ink font-mono">{c.name}</span>
                                </div>
                                <span
                                  className={`text-[9px] font-mono uppercase px-2 py-0.5 rounded-full border ${
                                    isRunning
                                      ? 'bg-emerald-500/10 text-tone-emerald border-emerald-500/30'
                                      : isDefined
                                      ? 'bg-amber-500/10 text-tone-amber border-amber-500/30'
                                      : 'bg-white/5 text-secondary border-line'
                                  }`}
                                >
                                  {c.status || 'unknown'}
                                </span>
                              </div>

                              <div className="space-y-1 text-xs font-mono text-secondary">
                                <div className="flex justify-between">
                                  <span className="text-secondary">Service</span>
                                  <span className="text-secondary">{c.service || '-'}</span>
                                </div>
                                <div className="flex justify-between">
                                  <span className="text-secondary">Image</span>
                                  <span className="text-tone-cyan truncate max-w-[180px]">{c.image || '-'}</span>
                                </div>
                                {c.id && c.id !== '-' && (
                                  <div className="flex justify-between">
                                    <span className="text-secondary">Container ID</span>
                                    <span className="text-secondary">{c.id}</span>
                                  </div>
                                )}
                                {c.ports && c.ports.length > 0 && (
                                  <div className="flex justify-between">
                                    <span className="text-secondary">Ports</span>
                                    <span className="text-tone-violet">{c.ports.join(', ')}</span>
                                  </div>
                                )}
                              </div>

                              <div className="pt-2 border-t border-line flex justify-end">
                                <button
                                  type="button"
                                  onClick={() => setActiveTab('faults')}
                                  className="text-[10px] font-mono text-tone-violet hover:text-tone-violet flex items-center gap-1 transition-colors cursor-pointer"
                                >
                                  <Zap className="w-3 h-3" />
                                  Target for Chaos Injection →
                                </button>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    ) : (
                      <div className="py-8 flex flex-col items-center justify-center text-center bg-inset border border-line rounded-2xl p-6">
                        <Boxes className="w-8 h-8 text-secondary mb-3" />
                        <h4 className="text-sm font-semibold text-secondary">No Docker containers detected</h4>
                        <p className="text-xs text-secondary mt-1 max-w-[360px]">
                          Run <code className="text-tone-cyan">noir scan</code> or <code className="text-tone-cyan">noir connect</code> in your company cluster or workspace to discover containers.
                        </p>
                      </div>
                    )}
                  </div>

                  {/* Technical Integration CLI Card */}
                  <div className="bg-white/5 border border-line rounded-[2.5rem] p-6 md:p-8 backdrop-blur-md shadow-lg space-y-4">
                    <h2 className="text-xl font-bold flex items-center gap-2">
                      <Terminal className="w-5 h-5 text-tone-violet" />
                      Company Telemetry Stream Registration
                    </h2>
                    <p className="text-xs text-secondary leading-relaxed font-light">
                      Run the central agent in your company cluster or deployment pipeline:
                    </p>
                    
                    <div className="bg-inset border border-line rounded-xl p-4 font-mono text-xs text-tone-violet space-y-2 overflow-x-auto">
                      <div># 1. Install Noir Agent</div>
                      <div className="text-secondary">$ npm install -g @noir/agent</div>
                      
                      <div className="pt-2"># 2. Connect project to company telemetry endpoint</div>
                      <div className="text-secondary">$ noir-agent connect --code={project.connection_code} --company</div>
                    </div>
                  </div>
                </div>

                {/* Right Column: Spec Sidebar */}
                <div className="space-y-6">
                  <div className="bg-white/5 border border-line rounded-[2.5rem] p-6 backdrop-blur-md shadow-lg space-y-6">
                    <h3 className="text-base font-bold flex items-center gap-2 border-b border-line pb-4">
                      <Settings className="w-4 h-4 text-tone-violet" />
                      Specifications
                    </h3>

                    <div className="space-y-4 font-mono text-xs">
                      <div>
                        <span className="text-secondary block text-[9px] uppercase tracking-wider mb-0.5">Deployment Type</span>
                        <span className="text-ink font-semibold uppercase">{project.architecture}</span>
                      </div>
                      <div>
                        <span className="text-secondary block text-[9px] uppercase tracking-wider mb-0.5">Visibility Mode</span>
                        <span className="text-ink font-semibold uppercase">{project.visibility}</span>
                      </div>
                      <div>
                        <span className="text-secondary block text-[9px] uppercase tracking-wider mb-0.5">Analysis Routine</span>
                        <span className="text-ink font-semibold uppercase">{project.analysis_mode}</span>
                      </div>
                      <div>
                        <span className="text-secondary block text-[9px] uppercase tracking-wider mb-0.5">Workspace Owner</span>
                        <span className="text-ink font-semibold">{project.owner?.username || 'Unknown'}</span>
                      </div>
                    </div>
                  </div>

                  <div className="bg-white/5 border border-line rounded-[2.5rem] p-6 backdrop-blur-md shadow-lg space-y-4 font-mono text-xs">
                    <div className="flex items-center gap-2.5 text-secondary">
                      <Calendar className="w-4 h-4 text-tone-violet" />
                      <div>
                        <span className="block text-[8px] uppercase text-secondary tracking-wider">Created</span>
                        <span>{new Date(project.created_at).toLocaleString()}</span>
                      </div>
                    </div>
                    <div className="flex items-center gap-2.5 text-secondary border-t border-line pt-3">
                      <Clock className="w-4 h-4 text-tone-violet" />
                      <div>
                        <span className="block text-[8px] uppercase text-secondary tracking-wider">Last Sync</span>
                        <span>{new Date(project.updated_at).toLocaleString()}</span>
                      </div>
                    </div>
                  </div>
                </div>

              </div>
            )}

            {/* FAULT INJECTION TAB */}
            {activeTab === 'faults' && (
              <FaultInjectionPanel 
                projectIdentifier={project.id || projectId || project.connection_code} 
                projectCode={project.connection_code} 
                initialContainers={project.profile?.docker_containers || []}
              />
            )}
          </motion.div>
        )}
      </div>
    </UserLayout>
  );
}
