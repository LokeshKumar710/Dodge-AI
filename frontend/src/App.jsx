import { useState } from 'react';
import Topbar from './components/Topbar';
import FormCard from './components/FormCard';
import ProgressTracker from './components/ProgressTracker';
import SuccessCard from './components/SuccessCard';
import ErrorCard from './components/ErrorCard';

// In dev Vite proxies /api → http://localhost:8000; set VITE_API_BASE for production.
const API_BASE = import.meta.env.VITE_API_BASE ?? '';

export default function App() {
  // phase: 'idle' | 'running' | 'done' | 'error'
  const [phase, setPhase] = useState('idle');
  const [errorMsg, setErrorMsg] = useState('');
  const [docBlob, setDocBlob] = useState(null);

  // ── API ──────────────────────────────────────────────────────────────────
  const handleGenerate = async ({ url, token }) => {
    setPhase('running');
    setErrorMsg('');
    setDocBlob(null);

    try {
      const res = await fetch(`${API_BASE}/api/v1/generate-doc`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url, token }),
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || `Server error ${res.status}`);
      }

      const blob = await res.blob();
      setDocBlob(blob);
      setPhase('done');
    } catch (err) {
      setPhase('error');
      setErrorMsg(err.message);
    }
  };

  // ── Download ─────────────────────────────────────────────────────────────
  const handleDownload = () => {
    if (!docBlob) return;
    const objUrl = URL.createObjectURL(docBlob);
    Object.assign(document.createElement('a'), {
      href: objUrl, download: 'documentation.docx',
    }).click();
    URL.revokeObjectURL(objUrl);
  };

  // ── Reset ────────────────────────────────────────────────────────────────
  const handleReset = () => {
    setPhase('idle');
    setDocBlob(null);
    setErrorMsg('');
  };

  return (
    <div className="app">
      <Topbar />

      <main className="main">

        {/* Hero — always visible, persistent throughout workflow */}
        <section className="hero">
          {/* <div className="hero-eyebrow">
            <span className="dot" />
            AI Documentation Generator
          </div> */}
          <h1>
            Turn any repo into<br />
            <em>clean documentation</em>
          </h1>
          <p className="hero-sub">
            Point at a GitHub or Azure DevOps repository and get a
            production-ready <strong>.docx</strong> file — generated in seconds.
          </p>
        </section>

        {/* Two-pane workspace — split only when running */}
        <div className={`workspace${phase === 'running' ? ' split' : ''}`}>

          {/* Left / center pane */}
          <div className="pane-form">

            {/* Form: shown in idle and running phases; hidden when done */}
            {phase !== 'done' && (
              <FormCard
                onGenerate={handleGenerate}
                isLoading={phase === 'running'}
              />
            )}

            {/* Success card: replaces form entirely when done */}
            {phase === 'done' && (
              <SuccessCard onDownload={handleDownload} onReset={handleReset} />
            )}

            {/* Error card: shown below the form */}
            {phase === 'error' && (
              <ErrorCard message={errorMsg} onReset={handleReset} />
            )}

          </div>

          {/* Right pane — progress panel slides in while running */}
          <div className="pane-status">
            {phase === 'running' && (
              <ProgressTracker isRunning={true} />
            )}
          </div>

        </div>
      </main>

      <footer className="footer">
        <div className="footer-links">
          <span>Powered by Azure OpenAI</span>
          <span className="footer-sep">·</span>
          <a href="https://github.com" target="_blank" rel="noreferrer">GitHub</a>
          <span className="footer-sep">·</span>
          <a href="https://azure.microsoft.com" target="_blank" rel="noreferrer">Azure DevOps</a>
        </div>
      </footer>
    </div>
  );
}
