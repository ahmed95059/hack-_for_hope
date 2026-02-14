# Matrice RBAC

| Action | DECLARANT | PSYCHOLOGUE | RESP_SOCIAL | SAFEGUARDING | DIRECTEUR_VILLAGE | NATIONAL | ADMIN_IT |
|---|---|---|---|---|---|---|---|
| Creer signalement | Oui | Oui | Oui | Non | Non | Non | Non |
| Voir signalements | Ses dossiers | Village | Village | Village | Village | National | Non (contenu metier) |
| Triage | Non | Oui | Oui | Oui | Non | Non | Non |
| Assignation | Non | Non | Oui | Oui | Non | Non | Non |
| Modifier statut workflow | Non | Oui | Oui | Oui | Oui | Oui | Non |
| Creer fiches (initiale/evaluation/DPE) | Non | Oui | Oui | Oui | Non | Non | Non |
| Creer plan d'action | Non | Non | Non | Non | Oui | Non | Non |
| Cloture finale nationale | Non | Non | Non | Non | Non | Oui | Non |
| Upload piece jointe | Oui | Oui | Oui | Oui | Non | Non | Non |
| Download piece jointe | Non | Oui | Oui | Oui | Oui | Oui | Non |
| Lancer anonymisation | Non | Non | Non | Oui | Non | Non | Non |
| Lancer IA | Non | Non | Non | Oui | Non | Non | Non |
| Gestions users/villages | Non | Non | Non | Non | Non | Non | Oui |
| Lecture audit logs | Non | Non | Non | Non | Non | Oui | Oui |

## Scope
- Regle par defaut : `user.village_id == resource.village_id`.
- Exception : `NATIONAL` (lecture globale/decision finale).
- `ADMIN_IT` administre sans lecture du contenu clinique.
