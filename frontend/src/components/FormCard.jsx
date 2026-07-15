import { useState } from 'react';
import { IconLink, IconKey, IconEye, IconEyeOff, IconSparkle } from './Icons';

const PROVIDERS = [
  { icon: '⬡', label: 'GitHub' },
  { icon: '◈', label: 'Azure DevOps' },
];

export default function FormCard({ onGenerate, isLoading }) {
  const [url,       setUrl]       = useState('');
  const [token,     setToken]     = useState('');
  const [showToken, setShowToken] = useState(false);

  const isValid = url.trim().length > 0 && token.trim().length > 0;

  const handleSubmit = (e) => {
    e.preventDefault();
    if (isValid && !isLoading) {
      onGenerate({ url: url.trim(), token: token.trim() });
    }
  };

  return (
    <div className="form-card">
      <div className="form-card-header">
        <div className="form-card-title">Generate documentation</div>
        <div className="provider-pills">
          {PROVIDERS.map(p => (
            <div key={p.label} className="provider-pill">
              <div className="provider-pill-dot">{p.icon}</div>
              {p.label}
            </div>
          ))}
        </div>
      </div>

      <form className="form-body" onSubmit={handleSubmit}>

        {/* Repository URL */}
        <div className="field">
          <label className="field-label" htmlFor="repo-url">
            Repository URL
            <span className="field-label-required">required</span>
          </label>
          <div className="input-wrap">
            <span className="input-prefix"><IconLink /></span>
            <input
              id="repo-url"
              className="field-input"
              type="url"
              placeholder="https://github.com/owner/repo"
              value={url}
              onChange={e => setUrl(e.target.value)}
              autoComplete="off"
              spellCheck="false"
            />
          </div>
          <p className="field-hint">
            GitHub: <code>github.com/owner/repo</code> &nbsp;or&nbsp;
            Azure: <code>dev.azure.com/org/proj/_git/repo</code>
          </p>
        </div>

        <div className="sep" />

        {/* PAT Token */}
        <div className="field">
          <label className="field-label" htmlFor="pat-token">
            Personal Access Token
            <span className="field-label-required">required</span>
          </label>
          <div className="input-wrap">
            <span className="input-prefix"><IconKey /></span>
            <input
              id="pat-token"
              className={`field-input${token && !showToken ? ' mono' : ''}`}
              type={showToken ? 'text' : 'password'}
              placeholder="ghp_••••••••••••••••••••"
              value={token}
              onChange={e => setToken(e.target.value)}
              autoComplete="off"
              spellCheck="false"
            />
            <span className="input-suffix">
              <button
                type="button"
                className="reveal-btn"
                onClick={() => setShowToken(v => !v)}
                title={showToken ? 'Hide token' : 'Reveal token'}
                aria-label={showToken ? 'Hide token' : 'Reveal token'}
              >
                {showToken ? <IconEyeOff /> : <IconEye />}
              </button>
            </span>
          </div>
          <p className="field-hint">
            Needs <strong style={{ color: 'var(--text-2)' }}>repo:read</strong> scope.&nbsp;
            <a
              href="https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens"
              target="_blank"
              rel="noreferrer"
            >
              Create a token →
            </a>
          </p>
        </div>

        <div className="sep" />

        {/* Submit */}
        <button
          id="btn-generate"
          className="btn-generate"
          type="submit"
          disabled={!isValid || isLoading}
        >
          {isLoading ? (
            <><div className="spinner" /> Generating documentation…</>
          ) : (
            <><IconSparkle /> Generate Documentation</>
          )}
        </button>

      </form>
    </div>
  );
}
