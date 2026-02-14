# SOS Safeguard Platform (Hackathon)

Plateforme interne complete pour SOS Villages d'Enfants Tunisie:
- workflow 3 niveaux (terrain -> triage -> gouvernance),
- RBAC + scope village,
- SLA 24h/12h avec escalade,
- audit logs,
- upload securise + ClamAV,
- anonymisation media via `deface` (CenterFace ONNX),
- priorisation IA locale (rule-based),
- front responsive par role.

## 1) Structure
- `backend/` API FastAPI + SQLAlchemy + JWT + RBAC + audit + MinIO presigned URLs.
- `worker/` Celery jobs (SLA, antivirus scan, anonymisation, scoring IA).
- `frontend/` React/Vite dashboards role-based.
- `infra/nginx/` reverse proxy.
- `docs/` architecture, RBAC, securite, choix IA.
- `deface-master/` librairie anonymisation ORB-HD incluse.

## 2) Lancement rapide
1. Copier la configuration:
```bash
cp .env.example .env
```
2. Demarrer la stack:
```bash
docker compose up --build
```
3. Initialiser des donnees de demo:
```bash
docker compose exec api python scripts/seed.py
```
4. Ouvrir:
- Front: `http://localhost:5173`
- API docs: `http://localhost:8000/docs`
- MinIO console: `http://localhost:9001`

## 3) Comptes de demo (password commun)
- Mot de passe: `ChangeMe123!`
- `declarant.tunis@sos.local`
- `psy.tunis@sos.local`
- `social.tunis@sos.local`
- `safe.tunis@sos.local`
- `director.tunis@sos.local`
- `national@sos.local`
- `admin.it@sos.local`

## 4) Endpoints critiques
- `POST /auth/login`
- `POST /reports`
- `POST /reports/{id}/triage`
- `POST /reports/{id}/assign`
- `PATCH /reports/{id}/status`
- `POST /reports/{id}/forms`
- `POST /reports/{id}/action-plan`
- `POST /reports/{id}/final`
- `POST /attachments/presign`
- `POST /attachments/{id}/mark-uploaded`
- `GET /attachments/{id}/download`
- `POST /reports/{id}/anonymize`
- `POST /reports/{id}/ai-generate`

## 5) Conformite CDC (resume)
- RBAC + ACL strictes : oui
- chiffrement donnees sensibles : oui (AES-GCM)
- audit logs complets : oui
- uploads securises + antivirus : oui
- SLA + notifications : oui
- IA priorisation + anonymisation avant IA : oui
- validation humaine obligatoire : oui

## 6) Limites connues (hackathon)
- MFA non implemente.
- RLS Postgres non active (controle scope au niveau API).
- LLM local non active par defaut (template IA rule-based livre).
"# hack-_for_hope" 
# hack-_for_hope
