# Architecture Technique

## 1) Vue globale
- `frontend/` : application React responsive par role (declarant, triage, direction village, national).
- `backend/` : API FastAPI (auth JWT, RBAC, workflow, SLA, audit, upload signe MinIO).
- `worker/` : Celery + beat (scan ClamAV, anonymisation texte/media, scoring gravite, enforcement SLA).
- `postgres` : donnees metier + journaux d'audit.
- `redis` : broker/queue Celery.
- `minio` : object storage des pieces jointes.
- `clamav` : antivirus stream pour uploads.
- `nginx` : reverse-proxy, limite taille body, point d'entree unique.

## 2) Flux principal
1. Declarant cree un signalement (`SUBMITTED`) -> creation SLA 24h.
2. Triage/assignation -> `TRIAGED` puis `ASSIGNED` -> SLA 24h marque `MET` + creation SLA 12h.
3. Fiche initiale + DPE -> `IN_ASSESSMENT`.
4. Validation directeur village -> `FOLLOW_UP` puis `AWAITING_NATIONAL_REVIEW`.
5. Cloture nationale -> `CLOSED`.

## 3) Pipeline securite fichiers
1. Client demande `POST /attachments/presign`.
2. API verifie RBAC/scope + mime allowlist + taille max.
3. Client upload directement sur MinIO via URL signee.
4. Client appelle `POST /attachments/{id}/mark-uploaded`.
5. Worker scanne ClamAV.
6. Statut:
- `QUARANTINED` si malware.
- `CLEAN` puis `REDACTION_REQUIRED` si media image/video.

## 4) Pipeline anonymisation IA
1. `POST /reports/{id}/anonymize` (role SAFEGUARDING).
2. Worker applique `deface` (CenterFace ONNX) sur images/videos.
3. Texte anonymise (email, tel, IDs, noms explicites).
4. `POST /reports/{id}/ai-generate` lance scoring gravite + rapport assiste.
5. Validation humaine obligatoire avant decision finale.

## 5) SLA et non-suppression
- Aucune suppression de ticket.
- `report_iterations` conserve toutes les phases et breaches.
- Beat Celery toutes les 5 minutes:
  - marque `BREACHED` si date depassee.
  - notifie safeguarding/direction.
  - ouvre iteration 12h apres breach 24h.
