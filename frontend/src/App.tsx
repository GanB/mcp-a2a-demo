import React, { useCallback, useEffect, useState } from 'react';
import CreditApplicationForm from './components/CreditApplicationForm';
import AgentPipelineView from './components/AgentPipelineView';
import RiskScoreDashboard from './components/RiskScoreDashboard';
import CreditDecisionReport from './components/CreditDecisionReport';
import AgentStatusPanel from './components/AgentStatusPanel';
import { EvaluationReport, getReport, getTaskStatus } from './api/client';

type View = 'form' | 'pipeline' | 'report';

export default function App() {
  const [view, setView] = useState<View>('form');
  const [taskId, setTaskId] = useState('');
  const [status, setStatus] = useState('');
  const [report, setReport] = useState<EvaluationReport | null>(null);

  const handleSubmitted = useCallback((id: string) => {
    setTaskId(id);
    setStatus('PENDING');
    setReport(null);
    setView('pipeline');
  }, []);

  // Poll for status updates
  useEffect(() => {
    if (!taskId || view !== 'pipeline') return;

    let mounted = true;
    const poll = async () => {
      try {
        const s = await getTaskStatus(taskId);
        if (!mounted) return;
        setStatus(s.status);

        if (s.status === 'COMPLETED' || s.status === 'FAILED') {
          const r = await getReport(taskId);
          if (mounted) {
            setReport(r);
            setView('report');
          }
        }
      } catch {
        // keep polling
      }
    };

    const interval = setInterval(poll, 1500);
    poll();

    return () => {
      mounted = false;
      clearInterval(interval);
    };
  }, [taskId, view]);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <h1 className="text-2xl font-bold text-gray-900">Credit Decisioning Platform</h1>
          <div className="flex gap-2">
            <button
              onClick={() => setView('form')}
              className={`px-3 py-1 text-sm rounded ${view === 'form' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700'}`}
            >
              New Application
            </button>
            {taskId && (
              <button
                onClick={() => setView(report ? 'report' : 'pipeline')}
                className={`px-3 py-1 text-sm rounded ${view !== 'form' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700'}`}
              >
                Current Evaluation
              </button>
            )}
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 py-6 space-y-6">
        {view === 'form' && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2">
              <CreditApplicationForm onSubmitted={handleSubmitted} />
            </div>
            <div>
              <AgentStatusPanel />
            </div>
          </div>
        )}

        {view === 'pipeline' && (
          <>
            <AgentPipelineView status={status} />
            <div className="text-center py-8">
              <div className="inline-block animate-spin rounded-full h-8 w-8 border-4 border-blue-500 border-t-transparent" />
              <p className="mt-2 text-gray-600">Processing evaluation...</p>
              <p className="text-sm text-gray-400">Task ID: {taskId}</p>
            </div>
          </>
        )}

        {view === 'report' && report && (
          <div className="space-y-6">
            <AgentPipelineView status={report.status} />

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {report.risk_score && (
                <RiskScoreDashboard riskScore={report.risk_score} />
              )}
              {report.credit_decision && (
                <CreditDecisionReport decision={report.credit_decision} />
              )}
            </div>

            {report.ratio_analysis && (
              <div className="bg-white rounded-lg shadow p-6">
                <h2 className="text-xl font-bold text-gray-800 mb-4">Financial Ratios</h2>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  {[
                    report.ratio_analysis.dscr,
                    report.ratio_analysis.leverage_ratio,
                    report.ratio_analysis.current_ratio,
                    report.ratio_analysis.ebitda_margin,
                  ].map((metric) => (
                    <div key={metric.name} className="text-center p-3 rounded bg-gray-50">
                      <p className="text-xs text-gray-500">{metric.name}</p>
                      <p className="text-2xl font-bold text-gray-800">{metric.value}</p>
                      <span
                        className={`text-xs font-medium px-2 py-0.5 rounded-full
                          ${metric.result === 'PASS' ? 'bg-green-100 text-green-700' : ''}
                          ${metric.result === 'FLAG' ? 'bg-yellow-100 text-yellow-700' : ''}
                          ${metric.result === 'FAIL' ? 'bg-red-100 text-red-700' : ''}
                        `}
                      >
                        {metric.result}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="text-center">
              <button
                onClick={() => { setView('form'); setTaskId(''); setReport(null); }}
                className="bg-blue-600 text-white px-6 py-2 rounded hover:bg-blue-700 font-medium"
              >
                New Application
              </button>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
