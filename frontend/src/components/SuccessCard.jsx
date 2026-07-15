import { IconDownload, IconRefresh, IconCheck, IconFile } from './Icons';

export default function SuccessCard({ onDownload, onReset }) {
  return (
    <div className="success-card">
      <div className="success-icon-wrap">
        <IconCheck />
      </div>

      <h2 className="success-title">Documentation ready</h2>
      <p className="success-sub">
        Your Word document has been generated successfully.
      </p>

      <div className="success-meta">
        <IconFile />
        <span>documentation.docx · Word Document</span>
      </div>

      <button id="btn-download" className="btn-download" onClick={onDownload}>
        <IconDownload />
        Download documentation.docx
      </button>

      <button id="btn-again" className="btn-ghost" onClick={onReset}>
        <IconRefresh />
        Generate another
      </button>
    </div>
  );
}
