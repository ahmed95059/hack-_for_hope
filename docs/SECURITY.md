# Securite Technique

## Authentification
- JWT access + refresh.
- Hash password `bcrypt`.
- Expiration courte access token.

## Confidentialite
- Chiffrement AES-GCM applicatif des champs sensibles (`description_encrypted`).
- HTTPS via reverse proxy en environnement de production.

## Contrôle d'accès
- RBAC strict (`ACTION_ROLES`) + scope village sur chaque resource.
- `ADMIN_IT` sans acces contenu metier.

## Audit
- Table `audit_logs` pour toutes actions sensibles:
  - creation/modification report,
  - triage/assignation/statut,
  - upload/download,
  - anonymisation/IA,
  - operations admin.

## Uploads
- Upload direct MinIO par URL signee.
- MIME allowlist et taille max 25 MB.
- Scan ClamAV avant mise a disposition.
- Quarantine automatique.

## Hardening
- Security headers (`CSP`, `X-Frame-Options`, `nosniff`).
- Rate limiting (`/auth/login`, `/attachments/presign`).
- Validation Pydantic sur toutes entrees API.
