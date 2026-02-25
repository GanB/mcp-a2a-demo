import React from 'react';
import {
  RadialBarChart,
  RadialBar,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts';

interface RiskData {
  overall: number;
  category: string;
  breakdown: {
    credit_history: number;
    financial_strength: number;
    collateral_coverage: number;
    market_conditions: number;
  };
}

interface Props {
  riskScore: RiskData;
}

const COLORS: Record<string, string> = {
  LOW: '#22c55e',
  MEDIUM: '#f59e0b',
  HIGH: '#ef4444',
};

const BAR_COLORS = ['#3b82f6', '#8b5cf6', '#06b6d4', '#10b981'];

export default function RiskScoreDashboard({ riskScore }: Props) {
  const gaugeData = [{ name: 'Score', value: riskScore.overall, fill: COLORS[riskScore.category] || '#6b7280' }];

  const breakdownData = [
    { name: 'Credit History', value: riskScore.breakdown.credit_history },
    { name: 'Financial', value: riskScore.breakdown.financial_strength },
    { name: 'Collateral', value: riskScore.breakdown.collateral_coverage },
    { name: 'Market', value: riskScore.breakdown.market_conditions },
  ];

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h2 className="text-xl font-bold text-gray-800 mb-4">Risk Score</h2>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Gauge */}
        <div className="flex flex-col items-center">
          <ResponsiveContainer width="100%" height={200}>
            <RadialBarChart
              cx="50%" cy="100%" innerRadius="60%" outerRadius="100%"
              startAngle={180} endAngle={0}
              barSize={20}
              data={gaugeData}
            >
              <RadialBar
                dataKey="value"
                cornerRadius={10}
                background={{ fill: '#e5e7eb' }}
              />
            </RadialBarChart>
          </ResponsiveContainer>
          <div className="text-center -mt-8">
            <span className="text-3xl font-bold" style={{ color: COLORS[riskScore.category] }}>
              {riskScore.overall}
            </span>
            <span className="text-gray-500 text-lg">/100</span>
          </div>
          <span
            className={`mt-2 px-3 py-1 rounded-full text-sm font-medium text-white`}
            style={{ backgroundColor: COLORS[riskScore.category] }}
          >
            {riskScore.category} RISK
          </span>
        </div>

        {/* Breakdown bar chart */}
        <div>
          <h3 className="text-sm font-medium text-gray-600 mb-2">Score Breakdown</h3>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={breakdownData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis type="number" domain={[0, 100]} />
              <YAxis type="category" dataKey="name" width={90} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                {breakdownData.map((_, i) => (
                  <Cell key={i} fill={BAR_COLORS[i]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
