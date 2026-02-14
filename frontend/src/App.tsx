import { useCallback, useEffect, useMemo, useState } from 'react';
import { apiClient } from './api/client';
import { LoginForm } from './components/LoginForm';
import { NotificationsPanel } from './components/NotificationsPanel';
import { ReportBoard } from './components/ReportBoard';
import { ReportCreateCard } from './components/ReportCreateCard';
import type { Report, Role, User } from './types';

function canCreateReport(role: Role): boolean {
  return role === 'DECLARANT' || role === 'PSYCHOLOGUE' || role === 'RESPONSABLE_SOCIAL';
}

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [reports, setReports] = useState<Report[]>([]);
  const [notifications, setNotifications] = useState<
    Array<{ id: number; type: string; payload: Record<string, unknown>; created_at: string }>
  >([]);
  const [error, setError] = useState<string | null>(null);

  const refreshAll = useCallback(async () => {
    if (!apiClient.hasToken()) return;
    const [profile, reportData, notifData] = await Promise.all([
      apiClient.me(),
      apiClient.listReports(),
      apiClient.listNotifications(),
    ]);
    setUser(profile);
    setReports(reportData);
    setNotifications(notifData);
  }, []);

  useEffect(() => {
    refreshAll().catch((err) => {
      apiClient.clearTokens();
      setUser(null);
      setError(err instanceof Error ? err.message : 'Erreur chargement');
    });
  }, [refreshAll]);

  const login = useCallback(async (email: string, password: string) => {
    const tokens = await apiClient.login(email, password);
    apiClient.setTokens(tokens);
    await refreshAll();
  }, [refreshAll]);

  const logout = () => {
    apiClient.clearTokens();
    setUser(null);
    setReports([]);
    setNotifications([]);
  };

  const runAction = async (action: () => Promise<unknown>) => {
    setError(null);
    try {
      await action();
      await refreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Action refusee');
    }
  };

  const kpis = useMemo(() => {
    return {
      total: reports.length,
      highRisk: reports.filter((r) => r.severity_score >= 65).length,
      waitingValidation: reports.filter((r) => r.status.includes('AWAITING')).length,
      closed: reports.filter((r) => r.status === 'CLOSED').length,
    };
  }, [reports]);

  if (!user) {
    return <LoginForm onLogin={login} />;
  }

  return (
    <div className="app-shell">
      <header className="app-header card">
        <div>
          <h1>SOS Safeguard Platform</h1>
          <p>
            {user.full_name} • {user.role} • Village {user.village_id ?? 'NATIONAL'}
          </p>
        </div>
        <button onClick={logout}>Deconnexion</button>
      </header>

      {error ? <div className="error-banner">{error}</div> : null}

      <section className="kpi-grid">
        <article className="card kpi"><h3>Dossiers</h3><p>{kpis.total}</p></article>
        <article className="card kpi"><h3>Risque sup egal HIGH</h3><p>{kpis.highRisk}</p></article>
        <article className="card kpi"><h3>En attente</h3><p>{kpis.waitingValidation}</p></article>
        <article className="card kpi"><h3>Clos</h3><p>{kpis.closed}</p></article>
      </section>

      <main className="layout-grid">
        <section className="stack">
          {canCreateReport(user.role) ? (
            <ReportCreateCard
              onCreate={(payload, attachments) =>
                runAction(async () => {
                  const report = await apiClient.createReport(payload);
                  if (attachments.length > 0) {
                    await apiClient.uploadAttachments(report.id, attachments);
                  }
                })
              }
            />
          ) : null}

          <ReportBoard
            role={user.role}
            reports={reports}
            onRefresh={refreshAll}
            onAction={runAction}
            triage={(id, category) => apiClient.triageReport(id, category)}
            assignReport={(id, assigneeId) => apiClient.assignReport(id, assigneeId)}
            updateStatus={(id, status) => apiClient.updateReportStatus(id, status)}
            createForm={(id, formType, payload) => apiClient.createForm(id, formType, payload)}
            createActionPlan={(id, payload) => apiClient.createActionPlan(id, payload)}
            createFinalReport={(id, payload) => apiClient.createFinalReport(id, payload)}
            anonymize={(id) => apiClient.triggerAnonymization(id)}
            generateAI={(id) => apiClient.triggerAI(id)}
          />
        </section>

        <aside className="stack">
          <NotificationsPanel items={notifications} />
          <section className="card">
            <h2>Raccourci workflow</h2>
            <ol>
              <li>Signalement terrain</li>
              <li>Triage et assignation</li>
              <li>Fiche initiale + DPE</li>
              <li>Validation direction village</li>
              <li>Revue nationale</li>
              <li>Cloture et archivage</li>
            </ol>
          </section>
        </aside>
      </main>
    </div>
  );
}
