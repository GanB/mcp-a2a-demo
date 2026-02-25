import React from 'react';

interface Props {
  status: string;
}

const STAGES = [
  { key: 'PENDING', label: 'Queued', agent: '' },
  { key: 'DOCUMENT_EXTRACTION', label: 'Document Extraction', agent: 'Document Agent' },
  { key: 'FINANCIAL_ANALYSIS', label: 'Financial Analysis', agent: 'Financial Agent' },
  { key: 'RISK_SCORING', label: 'Risk Scoring', agent: 'Risk Agent' },
  { key: 'DECISION', label: 'Credit Decision', agent: 'Decision Agent' },
  { key: 'COMPLETED', label: 'Complete', agent: '' },
];

function stageIndex(status: string): number {
  const idx = STAGES.findIndex((s) => s.key === status);
  return idx >= 0 ? idx : 0;
}

export default function AgentPipelineView({ status }: Props) {
  const current = stageIndex(status);
  const isFailed = status === 'FAILED';

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h2 className="text-xl font-bold text-gray-800 mb-4">Agent Pipeline</h2>
      <div className="flex items-center justify-between">
        {STAGES.map((stage, i) => {
          const isComplete = i < current;
          const isActive = i === current && !isFailed;
          const isPending = i > current;

          return (
            <React.Fragment key={stage.key}>
              <div className="flex flex-col items-center">
                <div
                  className={`w-10 h-10 rounded-full flex items-center justify-center text-sm font-bold
                    ${isComplete ? 'bg-green-500 text-white' : ''}
                    ${isActive ? 'bg-blue-500 text-white animate-pulse' : ''}
                    ${isPending ? 'bg-gray-200 text-gray-500' : ''}
                    ${isFailed && i === current ? 'bg-red-500 text-white' : ''}
                  `}
                >
                  {isComplete ? '\u2713' : i + 1}
                </div>
                <span className="text-xs mt-1 text-center max-w-[80px] text-gray-600">
                  {stage.label}
                </span>
                {stage.agent && (
                  <span className="text-[10px] text-gray-400">{stage.agent}</span>
                )}
              </div>
              {i < STAGES.length - 1 && (
                <div
                  className={`flex-1 h-1 mx-1 rounded ${
                    i < current ? 'bg-green-400' : 'bg-gray-200'
                  }`}
                />
              )}
            </React.Fragment>
          );
        })}
      </div>
      {isFailed && (
        <p className="mt-3 text-red-600 text-sm font-medium">Pipeline failed. Check report for details.</p>
      )}
    </div>
  );
}
