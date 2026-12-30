import { useEffect, useState } from 'react';
import { checkHealth } from './api';

export default function App() {
  const [status, setStatus] = useState('Checking backend...');

  useEffect(() => {
    checkHealth()
      .then((data) => setStatus(`Connected: ${JSON.stringify(data)}`))
      .catch((err) => setStatus(`Backend unreachable (${err.message})`));
  }, []);

  return (
    <div style={{ fontFamily: 'system-ui, sans-serif', padding: '2rem', maxWidth: '800px', margin: '0 auto' }}>
      <h1>PatchPilot</h1>
      <p>Self-healing CI/CD error triage agent dashboard.</p>
      <div style={{ padding: '1rem', borderRadius: '8px', background: '#f4f4f5', marginTop: '1rem' }}>
        <strong>Backend Status:</strong> {status}
      </div>
    </div>
  );
}
