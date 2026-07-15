import { IconDodgeLogo } from './Icons';

export default function Topbar() {
  return (
    <header className="topbar">
      <a className="topbar-logo" href="/" aria-label="Dodge AI home">
        <div className="topbar-logo-icon">
          <IconDodgeLogo />
        </div>
        <span className="topbar-brand">Dodge AI</span>
      </a>
    </header>
  );
}
