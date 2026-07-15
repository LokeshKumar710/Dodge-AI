import { useEffect, useState } from 'react';
import { IconCheck } from './Icons';

const STEPS = [
  { id: 'fetch',   label: 'Fetching repository files',    sub: 'Reading file tree via VCS API' },
  { id: 'analyse', label: 'Analysing source code',        sub: 'Parsing symbols, routes & structure' },
  { id: 'ai',      label: 'Generating with Azure OpenAI', sub: 'Running 4 documentation passes' },
  { id: 'build',   label: 'Building .docx document',      sub: 'Assembling styled Word file' },
];

const STEP_DELAYS = [3000, 8000, 20000]; // ms to advance steps 1 → 2 → 3

function useStepTimer(isRunning) {
  const [activeStep, setActiveStep] = useState(0);
  useEffect(() => {
    if (!isRunning) { setActiveStep(0); return; }
    setActiveStep(0);
    const timers = STEP_DELAYS.map((d, i) => setTimeout(() => setActiveStep(i + 1), d));
    return () => timers.forEach(clearTimeout);
  }, [isRunning]);
  return activeStep;
}

export default function ProgressTracker({ isRunning }) {
  const activeStep = useStepTimer(isRunning);

  const stepStatus = (idx) => {
    if (idx < activeStep) return 'done';
    if (idx === activeStep && isRunning) return 'active';
    return 'pending';
  };

  return (
    <div className="processing-panel">
      {/* Animated top shimmer */}
      <div className="processing-shimmer" />

      {/* Header */}
      <div className="processing-header">
        <div className="processing-title">
          <div className="spinner" />
          Generating documentation…
        </div>
        <div className="processing-sub">This usually takes 1–3 minutes</div>
      </div>

      {/* Step timeline */}
      <div className="processing-steps">
        {STEPS.map((step, i) => {
          const status = stepStatus(i);
          return (
            <div key={step.id} className={`proc-step ${status}`}>
              <div className="proc-node">
                {status === 'done'    && <IconCheck />}
                {status === 'active'  && <div className="spinner spinner-sm" />}
                {status === 'pending' && i + 1}
              </div>
              <div className="proc-step-body">
                <div className="proc-step-label">{step.label}</div>
                {status === 'active' && (
                  <div className="proc-step-sub">{step.sub}</div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export { STEPS };
