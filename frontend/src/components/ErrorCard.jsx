import { IconAlert, IconRefresh } from './Icons';

export default function ErrorCard({ message, onReset }) {
  return (
    <div className="error-card">
      <div className="error-icon-wrap">
        <IconAlert />
      </div>

      <div className="error-body">
        <div className="error-title">Generation failed</div>
        <p className="error-msg">{message}</p>
        <button
          id="btn-retry"
          className="btn-ghost"
          onClick={onReset}
          style={{ marginTop: 0 }}
        >
          <IconRefresh />
          Try again
        </button>
      </div>
    </div>
  );
}
