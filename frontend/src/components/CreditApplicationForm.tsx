import React, { useState } from 'react';
import { CreditEvaluationRequest, submitEvaluation } from '../api/client';

interface Props {
  onSubmitted: (taskId: string) => void;
}

const INITIAL: CreditEvaluationRequest = {
  borrower_name: '',
  loan_amount: 500000,
  loan_purpose: 'Working capital',
  collateral_value: 750000,
  industry_code: '5411',
  financial_docs: [],
  years_in_business: 5,
  credit_history_score: 700,
  existing_debt: 100000,
  annual_revenue: 5000000,
};

export default function CreditApplicationForm({ onSubmitted }: Props) {
  const [form, setForm] = useState<CreditEvaluationRequest>(INITIAL);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const set = (field: keyof CreditEvaluationRequest) => (
    e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>
  ) => {
    const val = e.target.type === 'number' ? Number(e.target.value) : e.target.value;
    setForm((prev) => ({ ...prev, [field]: val }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const { task_id } = await submitEvaluation(form);
      onSubmitted(task_id);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Submission failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="bg-white rounded-lg shadow p-6 space-y-4">
      <h2 className="text-xl font-bold text-gray-800">Credit Application</h2>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700">Borrower Name</label>
          <input type="text" value={form.borrower_name} onChange={set('borrower_name')}
            className="mt-1 block w-full rounded border-gray-300 shadow-sm focus:ring-blue-500 focus:border-blue-500 border p-2" />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700">Loan Amount ($)</label>
          <input type="number" value={form.loan_amount} onChange={set('loan_amount')}
            className="mt-1 block w-full rounded border-gray-300 shadow-sm focus:ring-blue-500 focus:border-blue-500 border p-2" />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700">Loan Purpose</label>
          <input type="text" value={form.loan_purpose} onChange={set('loan_purpose')}
            className="mt-1 block w-full rounded border-gray-300 shadow-sm focus:ring-blue-500 focus:border-blue-500 border p-2" />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700">Collateral Value ($)</label>
          <input type="number" value={form.collateral_value} onChange={set('collateral_value')}
            className="mt-1 block w-full rounded border-gray-300 shadow-sm focus:ring-blue-500 focus:border-blue-500 border p-2" />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700">Industry Code (NAICS)</label>
          <input type="text" value={form.industry_code} onChange={set('industry_code')}
            className="mt-1 block w-full rounded border-gray-300 shadow-sm focus:ring-blue-500 focus:border-blue-500 border p-2" />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700">Years in Business</label>
          <input type="number" value={form.years_in_business} onChange={set('years_in_business')}
            className="mt-1 block w-full rounded border-gray-300 shadow-sm focus:ring-blue-500 focus:border-blue-500 border p-2" />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700">Credit Score (300-850)</label>
          <input type="number" value={form.credit_history_score} onChange={set('credit_history_score')} min={300} max={850}
            className="mt-1 block w-full rounded border-gray-300 shadow-sm focus:ring-blue-500 focus:border-blue-500 border p-2" />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700">Annual Revenue ($)</label>
          <input type="number" value={form.annual_revenue} onChange={set('annual_revenue')}
            className="mt-1 block w-full rounded border-gray-300 shadow-sm focus:ring-blue-500 focus:border-blue-500 border p-2" />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700">Existing Debt ($)</label>
          <input type="number" value={form.existing_debt} onChange={set('existing_debt')}
            className="mt-1 block w-full rounded border-gray-300 shadow-sm focus:ring-blue-500 focus:border-blue-500 border p-2" />
        </div>
      </div>

      {error && <p className="text-red-600 text-sm">{error}</p>}

      <button type="submit" disabled={loading}
        className="w-full bg-blue-600 text-white py-2 px-4 rounded hover:bg-blue-700 disabled:opacity-50 font-medium">
        {loading ? 'Submitting...' : 'Submit for Evaluation'}
      </button>
    </form>
  );
}
