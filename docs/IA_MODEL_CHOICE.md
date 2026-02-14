# Choix des modeles IA et anonymisation

## Anonymisation media (obligatoire)
- Outil: `deface` (repo ORB-HD, MIT).
- Mode: `--replacewith blur`, `--thresh 0.15`, `--mask-scale 1.3`, backend `auto`.
- Moteur detection: `CenterFace ONNX`.
- Cible: images + videos.

## Anonymisation texte
- Regex deterministic: email, telephone, identifiants.
- Pseudonymisation des codes enfant pour usage IA.

## Priorisation gravite
- Moteur rule-based explicable:
  - urgence,
  - mots-cles critiques,
  - historique signalements.
- Sorties: `severity_score` (0-100), `priority_label`, `suggested_actions`.

## Generation rapport assiste
- MVP: template structure a partir du texte anonymise + score.
- Validation humaine obligatoire (pas de decision automatique).
