import { useMemo, useState } from 'react';
import type { Report, Role } from '../types';

interface ReportBoardProps {
  role: Role;
  reports: Report[];
  onRefresh: () => Promise<void>;
  onAction: (action: () => Promise<unknown>) => Promise<void>;
  triage: (reportId: number, category: 'SAFEGUARDING' | 'CARE' | 'FALSE_ALERT') => Promise<unknown>;
  assignReport: (reportId: number, assigneeId: number) => Promise<unknown>;
  updateStatus: (reportId: number, status: string) => Promise<unknown>;
  createForm: (reportId: number, formType: string, payload: Record<string, unknown>) => Promise<unknown>;
  createActionPlan: (reportId: number, payload: Record<string, unknown>) => Promise<unknown>;
  createFinalReport: (reportId: number, payload: Record<string, unknown>) => Promise<unknown>;
  anonymize: (reportId: number) => Promise<unknown>;
  generateAI: (reportId: number) => Promise<unknown>;
}

const NEXT_STATUS: Record<string, string> = {
  SUBMITTED: 'TRIAGED',
  TRIAGED: 'ASSIGNED',
  ASSIGNED: 'IN_ASSESSMENT',
  IN_ASSESSMENT: 'AWAITING_VILLAGE_DECISION',
  AWAITING_VILLAGE_DECISION: 'FOLLOW_UP',
  FOLLOW_UP: 'AWAITING_NATIONAL_REVIEW',
  AWAITING_NATIONAL_REVIEW: 'CLOSED',
};

export function ReportBoard(props: ReportBoardProps) {
  const [selected, setSelected] = useState<Report | null>(null);
  const [assigneeId, setAssigneeId] = useState('1');

  const sortedReports = useMemo(
    () => [...props.reports].sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at)),
    [props.reports]
  );

  return (
    <section className="card">
      <div className="row-between">
        <h2>Dossiers</h2>
        <button onClick={props.onRefresh}>Actualiser</button>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Programme</th>
              <th>Type</th>
              <th>Urgence</th>
              <th>Statut declarant</th>
              <th>Gravite</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {sortedReports.map((report) => (
              <tr key={report.id}>
                <td>#{report.id}</td>
                <td>{report.program_name}</td>
                <td>{report.incident_type}</td>
                <td>{report.urgency}</td>
                <td>{report.public_status}</td>
                <td>{report.severity_score}</td>
                <td>
                  <button onClick={() => setSelected(report)}>Ouvrir</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selected ? (
        <div className="drawer">
          <div className="row-between">
            <h3>Dossier #{selected.id}</h3>
            <button onClick={() => setSelected(null)}>Fermer</button>
          </div>
          <p>
            <strong>Status workflow:</strong> {selected.status}
          </p>
          <p>
            <strong>Status declarant:</strong> {selected.public_status}
          </p>
          <p>
            <strong>Signalement anonyme:</strong> {selected.is_anonymous ? 'Oui' : 'Non'}
          </p>

          {(props.role === 'PSYCHOLOGUE' || props.role === 'RESPONSABLE_SOCIAL' || props.role === 'SAFEGUARDING') && (
            <div className="actions-grid">
              <button onClick={() => props.onAction(() => props.triage(selected.id, 'SAFEGUARDING'))}>Triage SAFEGUARDING</button>
              <button onClick={() => props.onAction(() => props.triage(selected.id, 'CARE'))}>Triage CARE</button>
              <label>
                Assignee ID
                <input value={assigneeId} onChange={(e) => setAssigneeId(e.target.value)} />
              </label>
              <button onClick={() => props.onAction(() => props.assignReport(selected.id, Number(assigneeId)))}>
                Assigner
              </button>
              <button onClick={() => props.onAction(() => props.createForm(selected.id, 'INITIAL', { note: 'Fiche initiale' }))}>
                Ajouter fiche initiale
              </button>
              <button onClick={() => props.onAction(() => props.createForm(selected.id, 'DPE', { dpe: 'Brouillon DPE' }))}>
                Ajouter DPE
              </button>
              {NEXT_STATUS[selected.status] ? (
                <button onClick={() => props.onAction(() => props.updateStatus(selected.id, NEXT_STATUS[selected.status]))}>
                  Statut suivant
                </button>
              ) : null}
            </div>
          )}

          {props.role === 'DIRECTEUR_VILLAGE' && (
            <div className="actions-grid">
              <button
                onClick={() =>
                  props.onAction(() => props.createActionPlan(selected.id, { decision: 'Validation plan action village' }))
                }
              >
                Creer plan d'action
              </button>
              {NEXT_STATUS[selected.status] ? (
                <button onClick={() => props.onAction(() => props.updateStatus(selected.id, NEXT_STATUS[selected.status]))}>
                  Pousser workflow
                </button>
              ) : null}
            </div>
          )}

          {props.role === 'SAFEGUARDING' && (
            <div className="actions-grid">
              <button onClick={() => props.onAction(() => props.anonymize(selected.id))}>Anonymiser media + texte</button>
              <button onClick={() => props.onAction(() => props.generateAI(selected.id))}>Generer rapport IA</button>
            </div>
          )}

          {props.role === 'NATIONAL' && (
            <div className="actions-grid">
              <button
                onClick={() => props.onAction(() => props.createFinalReport(selected.id, { conclusion: 'Cloture nationale' }))}
              >
                Cloture finale nationale
              </button>
            </div>
          )}
        </div>
      ) : null}
    </section>
  );
}
