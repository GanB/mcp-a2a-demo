const API_BASE = '/api/v1';

export interface CreditEvaluationRequest {
  borrower_name: string;
  loan_amount: number;
  loan_purpose: string;
  collateral_value: number;
  industry_code: string;
  financial_docs: string[];
  years_in_business: number;
  credit_history_score: number;
  existing_debt: number;
  annual_revenue: number;
}

export interface TaskStatus {
  task_id: string;
  status: string;
  error?: string;
}

export interface EvaluationReport {
  task_id: string;
  status: string;
  application?: Record<string, unknown>;
  financial_data?: Record<string, unknown>;
  ratio_analysis?: {
    borrower_id: string;
    dscr: { name: string; value: number; result: string };
    leverage_ratio: { name: string; value: number; result: string };
    current_ratio: { name: string; value: number; result: string };
    ebitda_margin: { name: string; value: number; result: string };
    overall_financial_health: string;
  };
  risk_score?: {
    borrower_id: string;
    overall: number;
    category: string;
    breakdown: {
      credit_history: number;
      financial_strength: number;
      collateral_coverage: number;
      market_conditions: number;
    };
  };
  credit_decision?: {
    borrower_id: string;
    decision: string;
    rationale: string;
    conditions: string[];
    risk_score: number;
    max_approved_amount: number | null;
  };
  error?: string;
}

export interface AgentStatus {
  agent_id: string;
  name: string;
  healthy: boolean;
  description: string;
}

export async function submitEvaluation(data: CreditEvaluationRequest): Promise<{ task_id: string }> {
  const res = await fetch(`${API_BASE}/credit/evaluate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function getTaskStatus(taskId: string): Promise<TaskStatus> {
  const res = await fetch(`${API_BASE}/credit/${taskId}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function getReport(taskId: string): Promise<EvaluationReport> {
  const res = await fetch(`${API_BASE}/credit/${taskId}/report`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function getAgentStatus(): Promise<AgentStatus[]> {
  const res = await fetch(`${API_BASE}/agents/status`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}
