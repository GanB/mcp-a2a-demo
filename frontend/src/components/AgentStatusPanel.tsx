import React, { useEffect, useState } from 'react';
import { AgentStatus, getAgentStatus } from '../api/client';

export default function AgentStatusPanel() {
  const [agents, setAgents] = useState<AgentStatus[]>([]);
  const [error, setError] = useState('');

  useEffect(() => {
    let mounted = true;

    const poll = async () => {
      try {
        const data = await getAgentStatus();
        if (mounted) setAgents(data);
      } catch {
        if (mounted) setError('Unable to reach API');
      }
    };

    poll();
    const interval = setInterval(poll, 10000);
    return () => {
      mounted = false;
      clearInterval(interval);
    };
  }, []);

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h2 className="text-xl font-bold text-gray-800 mb-4">Agent Status</h2>
      {error && <p className="text-red-500 text-sm mb-2">{error}</p>}
      <div className="space-y-2">
        {agents.length === 0 && !error && (
          <p className="text-gray-500 text-sm">No agents registered</p>
        )}
        {agents.map((agent) => (
          <div key={agent.agent_id} className="flex items-center justify-between py-2 border-b border-gray-100 last:border-0">
            <div>
              <p className="font-medium text-gray-800">{agent.name}</p>
              <p className="text-xs text-gray-500">{agent.description}</p>
            </div>
            <span
              className={`w-3 h-3 rounded-full ${
                agent.healthy ? 'bg-green-500' : 'bg-red-500'
              }`}
              title={agent.healthy ? 'Healthy' : 'Offline'}
            />
          </div>
        ))}
      </div>
    </div>
  );
}
