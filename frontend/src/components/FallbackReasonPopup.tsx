import { useEffect } from 'react';

interface FallbackReasonPopupProps {
  reason: string;
  onClose: () => void;
  provider?: string;
  model?: string;
}

export const FallbackReasonPopup: React.FC<FallbackReasonPopupProps> = ({ reason, onClose, provider, model }) => {
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') onClose();
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        className="profile-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="profile-dialog-title"
        onClick={event => event.stopPropagation()}
      >
        <h2 id="profile-dialog-title">Profile built from resume keywords</h2>
        <p>
          The AI profile builder was unavailable, so JobPilot read your role, skills and
          keywords directly from the resume text. Matching still uses those keywords, but it
          may be less precise than an AI-built profile.
        </p>
        <p className="profile-dialog-reason">{reason}</p>
        {provider && (
          <p className="profile-dialog-meta">
            Configured provider: {provider} · Model: {model || 'Unknown'}
          </p>
        )}
        <div className="profile-dialog-actions">
          <button className="primary" onClick={onClose}>Got it</button>
        </div>
      </div>
    </div>
  );
};
