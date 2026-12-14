import { useState } from 'react';
import { BriefcaseBusiness, FileUser, MapPin, Pencil, Sparkles, Target, XCircle } from 'lucide-react';
import { api } from '../services/api';

type ResumeLike = { id: number; filename: string; profile: Record<string, any> };
type Draft = { headline: string; seniority: string; years_experience: string; summary: string; skills: string; domains: string; roles: string; locations: string; achievements: string };

const toDraft = (p: Record<string, any>): Draft => ({
  headline: p.headline || '', seniority: p.seniority || '',
  years_experience: p.years_experience == null ? '' : String(p.years_experience),
  summary: p.summary || '',
  skills: (p.skills || []).join('\n'), domains: (p.domains || []).join('\n'), roles: (p.roles || []).join('\n'),
  locations: (p.locations || []).join('\n'), achievements: (p.achievements || []).join('\n'),
});
const toList = (text: string) => text.split('\n').map(s => s.trim()).filter(Boolean);

/** Edits the candidate profile stored with one resume. Saving re-scores that resume's job matches. */
export function ProfileEditor({ resume, onClose, onSaved, onError }: {
  resume: ResumeLike;
  onClose: () => void;
  onSaved: (matched: number) => void | Promise<void>;
  onError: (message: string) => void;
}) {
  const [draft, setDraft] = useState<Draft>(() => toDraft(resume.profile));
  const [saving, setSaving] = useState(false);
  const set = (patch: Partial<Draft>) => setDraft(d => ({ ...d, ...patch }));

  async function save() {
    setSaving(true);
    try {
      const years = parseInt(draft.years_experience, 10);
      const r = await api(`/resumes/${resume.id}/profile`, {
        method: 'PATCH',
        body: JSON.stringify({
          headline: draft.headline, seniority: draft.seniority || null,
          years_experience: Number.isNaN(years) ? null : years, summary: draft.summary,
          skills: toList(draft.skills), domains: toList(draft.domains), roles: toList(draft.roles),
          locations: toList(draft.locations), achievements: toList(draft.achievements),
        }),
      });
      await onSaved(r.matched ?? 0);
    } catch (e: any) {
      onError(`Could not save profile: ${e.message}`);
    } finally {
      setSaving(false);
    }
  }

  const area = (key: 'skills' | 'roles' | 'domains' | 'locations' | 'achievements', rows: number) => (
    <label className="draft-field"><textarea rows={rows} value={draft[key]} onChange={e => set({ [key]: e.target.value })} /></label>
  );

  return (
    <section className="panel preferences-panel">
      <div className="panel-heading">
        <div>
          <h3><Pencil size={19} /> Edit profile</h3>
          <p>Profile extracted from {resume.filename}. Saving re-scores the job matches for this resume. One item per line in the lists.</p>
        </div>
        <button className="close-detail" aria-label="Close profile editor" onClick={onClose}><XCircle size={18} /></button>
      </div>
      <div className="pref-grid">
        <div className="pref-section">
          <h4><FileUser size={16} /> Headline and level</h4>
          <p>How you describe yourself to employers.</p>
          <label className="draft-field">Headline<input value={draft.headline} onChange={e => set({ headline: e.target.value })} placeholder="e.g. Senior Software Engineer" /></label>
          <label className="draft-field">Seniority<input value={draft.seniority} onChange={e => set({ seniority: e.target.value })} placeholder="e.g. Senior" /></label>
          <label className="draft-field">Years of experience<input type="number" min={0} max={60} value={draft.years_experience} onChange={e => set({ years_experience: e.target.value })} /></label>
        </div>
        <div className="pref-section">
          <h4>Summary</h4>
          <p>A short professional summary.</p>
          <label className="draft-field"><textarea rows={8} value={draft.summary} onChange={e => set({ summary: e.target.value })} /></label>
        </div>
        <div className="pref-section"><h4><Target size={16} /> Skills</h4><p>Technologies and tools.</p>{area('skills', 7)}</div>
        <div className="pref-section"><h4><BriefcaseBusiness size={16} /> Roles</h4><p>Job titles held or targeted.</p>{area('roles', 7)}</div>
        <div className="pref-section"><h4>Domains</h4><p>Industries you have worked in.</p>{area('domains', 5)}</div>
        <div className="pref-section"><h4><MapPin size={16} /> Locations</h4><p>Where you are based or can work.</p>{area('locations', 5)}</div>
        <div className="pref-section" style={{ gridColumn: '1 / -1' }}><h4><Sparkles size={16} /> Achievements</h4><p>Notable accomplishments.</p>{area('achievements', 6)}</div>
      </div>
      <div className="panel-footer">
        <button className="primary" disabled={saving} onClick={save}>{saving ? 'Saving...' : 'Save profile'}</button>
        <button className="secondary" disabled={saving} onClick={() => setDraft(toDraft(resume.profile))}>Discard changes</button>
        <button className="secondary" disabled={saving} onClick={onClose}>Close</button>
      </div>
    </section>
  );
}
