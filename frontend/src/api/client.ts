import type { Report, ReportDetail, Tokens, User } from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

function toErrorMessage(input: unknown): string {
  if (typeof input === 'string') {
    return input;
  }

  if (Array.isArray(input)) {
    const parts = input
      .map((item) => {
        if (typeof item === 'string') {
          return item;
        }
        if (item && typeof item === 'object') {
          const rec = item as Record<string, unknown>;
          const loc = Array.isArray(rec.loc) ? rec.loc.join('.') : '';
          const msg = typeof rec.msg === 'string' ? rec.msg : JSON.stringify(rec);
          return loc ? `${loc}: ${msg}` : msg;
        }
        return String(item);
      })
      .filter(Boolean);
    return parts.join(' | ');
  }

  if (input && typeof input === 'object') {
    const rec = input as Record<string, unknown>;
    if (typeof rec.message === 'string') {
      return rec.message;
    }
    if (typeof rec.error === 'string') {
      return rec.error;
    }
    if (typeof rec.detail === 'string') {
      return rec.detail;
    }
    return JSON.stringify(rec);
  }

  return 'Erreur inconnue';
}

class ApiClient {
  private accessToken: string | null = localStorage.getItem('access_token');
  private refreshToken: string | null = localStorage.getItem('refresh_token');

  setTokens(tokens: Tokens) {
    this.accessToken = tokens.access_token;
    this.refreshToken = tokens.refresh_token;
    localStorage.setItem('access_token', tokens.access_token);
    localStorage.setItem('refresh_token', tokens.refresh_token);
  }

  clearTokens() {
    this.accessToken = null;
    this.refreshToken = null;
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
  }

  hasToken() {
    return Boolean(this.accessToken);
  }

  private async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const headers = new Headers(init.headers || {});
    headers.set('Content-Type', 'application/json');
    if (this.accessToken) {
      headers.set('Authorization', `Bearer ${this.accessToken}`);
    }

    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers,
    });

    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      const detail = (body as Record<string, unknown>).detail;
      throw new Error(toErrorMessage(detail ?? body) || `HTTP ${response.status}`);
    }

    return response.json();
  }

  login(email: string, password: string) {
    return this.request<Tokens>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
  }

  me() {
    return this.request<User>('/auth/me');
  }

  listReports() {
    return this.request<Report[]>('/reports');
  }

  getReport(reportId: number) {
    return this.request<ReportDetail>(`/reports/${reportId}`);
  }

  createReport(payload: {
    is_anonymous: boolean;
    program_name: string;
    abuser_first_name: string;
    abuser_last_name: string;
    child_first_name: string;
    child_last_name: string;
    incident_type: string;
    urgency: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
    description: string;
    child_pseudo_code?: string;
  }) {
    return this.request<Report>('/reports', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  presignAttachment(payload: { report_id: number; filename: string; mime_type: string; size_bytes: number }) {
    return this.request<{ attachment_id: number; object_key: string; upload_url: string; expires_in_seconds: number }>(
      '/attachments/presign',
      {
        method: 'POST',
        body: JSON.stringify(payload),
      }
    );
  }

  markAttachmentUploaded(attachmentId: number) {
    return this.request<{ attachment_id: number; status: string }>(`/attachments/${attachmentId}/mark-uploaded`, {
      method: 'POST',
      body: JSON.stringify({}),
    });
  }

  async uploadAttachments(reportId: number, files: File[]): Promise<void> {
    for (const file of files) {
      const mimeType = file.type || 'application/octet-stream';
      const presign = await this.presignAttachment({
        report_id: reportId,
        filename: file.name,
        mime_type: mimeType,
        size_bytes: file.size,
      });

      const uploadResponse = await fetch(presign.upload_url, {
        method: 'PUT',
        headers: { 'Content-Type': mimeType },
        body: file,
      });
      if (!uploadResponse.ok) {
        throw new Error(`Upload echoue pour ${file.name}`);
      }

      await this.markAttachmentUploaded(presign.attachment_id);
    }
  }

  triageReport(reportId: number, triage_category: 'SAFEGUARDING' | 'CARE' | 'FALSE_ALERT', note?: string) {
    return this.request<Report>(`/reports/${reportId}/triage`, {
      method: 'POST',
      body: JSON.stringify({ triage_category, note }),
    });
  }

  assignReport(reportId: number, assignee_user_id: number) {
    return this.request<{ message: string }>(`/reports/${reportId}/assign`, {
      method: 'POST',
      body: JSON.stringify({ assignee_user_id }),
    });
  }

  updateReportStatus(reportId: number, status: string, note?: string) {
    return this.request<Report>(`/reports/${reportId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status, note }),
    });
  }

  createForm(reportId: number, form_type: string, payload: Record<string, unknown>) {
    return this.request<{ message: string }>(`/reports/${reportId}/forms`, {
      method: 'POST',
      body: JSON.stringify({ form_type, payload }),
    });
  }

  createActionPlan(reportId: number, payload: Record<string, unknown>) {
    return this.request<{ message: string }>(`/reports/${reportId}/action-plan`, {
      method: 'POST',
      body: JSON.stringify({ payload }),
    });
  }

  createFinalReport(reportId: number, payload: Record<string, unknown>) {
    return this.request<{ message: string }>(`/reports/${reportId}/final`, {
      method: 'POST',
      body: JSON.stringify({ payload }),
    });
  }

  triggerAnonymization(reportId: number, notes?: string) {
    return this.request<{ message: string }>(`/reports/${reportId}/anonymize`, {
      method: 'POST',
      body: JSON.stringify({ notes }),
    });
  }

  triggerAI(reportId: number, model_name = 'rules+template-v1') {
    return this.request<{ message: string }>(`/reports/${reportId}/ai-generate`, {
      method: 'POST',
      body: JSON.stringify({ model_name }),
    });
  }

  listNotifications() {
    return this.request<Array<{ id: number; type: string; payload: Record<string, unknown>; created_at: string }>>(
      '/notifications'
    );
  }
}

export const apiClient = new ApiClient();
