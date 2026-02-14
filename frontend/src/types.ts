export type Role =
  | 'DECLARANT'
  | 'PSYCHOLOGUE'
  | 'RESPONSABLE_SOCIAL'
  | 'SAFEGUARDING'
  | 'DIRECTEUR_VILLAGE'
  | 'NATIONAL'
  | 'ADMIN_IT';

export type ReportStatus =
  | 'SUBMITTED'
  | 'TRIAGED'
  | 'ASSIGNED'
  | 'IN_ASSESSMENT'
  | 'AWAITING_VILLAGE_DECISION'
  | 'FOLLOW_UP'
  | 'AWAITING_NATIONAL_REVIEW'
  | 'CLOSED';

export interface User {
  id: number;
  full_name: string;
  email: string;
  role: Role;
  village_id: number | null;
}

export interface Report {
  id: number;
  created_by: number | null;
  village_id: number;
  is_anonymous: boolean;
  program_name: string;
  incident_type: string;
  urgency: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  status: ReportStatus;
  public_status: 'EN_ATTENTE' | 'EN_COURS_DE_TRAITEMENT' | 'FAUSSE_SIGNALEMENT' | 'CLOTURE' | string;
  triage_category: 'SAFEGUARDING' | 'CARE' | 'FALSE_ALERT' | null;
  severity_score: number;
  child_pseudo_code: string;
  created_at: string;
}

export interface ReportDetail extends Report {
  description: string;
  abuser_first_name: string;
  abuser_last_name: string;
  child_first_name: string;
  child_last_name: string;
}

export interface Tokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}
