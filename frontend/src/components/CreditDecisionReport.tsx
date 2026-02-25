import React from 'react';

interface DecisionData {
  borrower_id: string;
  decision: string;
  rationale: string;
  conditions: string[];
  risk_score: number;
  max_approved_amount: number | null;
}

interface Props {
  decision: DecisionData;
}

const BADGE: Record<string, { bg: string; text: string }> = {
  APPROVE: { bg: 'bg-green-100', text: 'text-green-800' },
  DECLINE: { bg: 'bg-red-100', text: 'text-red-800' },
  REFER: { bg: 'bg-yellow-100', text: 'text-yellow-800' },
};

export default function CreditDecisionReport({ decision }: Props) {
  const badge = BADGE[decision.decision] || BADGE.REFER;

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-bold text-gray-800">Credit Decision</h2>
        <span className={`px-4 py-1 rounded-full text-sm font-bold ${badge.bg} ${badge.text}`}>
          {decision.decision}
        </span>
      </div>

      <div className="space-y-3">
        <div>
          <h3 className="text-sm font-medium text-gray-500">Borrower ID</h3>
          <p className="text-gray-800">{decision.borrower_id}</p>
        </div>

        <div>
          <h3 className="text-sm font-medium text-gray-500">Rationale</h3>
          <p className="text-gray-800">{decision.rationale}</p>
        </div>

        {decision.max_approved_amount !== null && decision.max_approved_amount > 0 && (
          <div>
            <h3 className="text-sm font-medium text-gray-500">Max Approved Amount</h3>
            <p className="text-gray-800 font-semibold">
              ${decision.max_approved_amount.toLocaleString()}
            </p>
          </div>
        )}

        {decision.conditions.length > 0 && (
          <div>
            <h3 className="text-sm font-medium text-gray-500">Conditions</h3>
            <ul className="list-disc list-inside text-gray-700 text-sm mt-1">
              {decision.conditions.map((c, i) => (
                <li key={i}>{c}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
