---
name: suivi-candidatures
description: Tient le tableau de suivi des candidatures d'un demandeur d'emploi (offres, dates, statut, contacts, relances) - ajout et mise à jour en une phrase, point du jour (relances dues en jours ouvrés hors fériés, entretiens à préparer, offres en attente), tableau de bord visuel, rappels dans l'agenda et bilan mensuel des démarches utile pour justifier sa recherche active. À utiliser pour organiser une recherche d'emploi, savoir quoi faire aujourd'hui ou faire le point.
---

# Suivi des candidatures

## Format du fichier

Un CSV `candidatures.csv` (séparateur `;`) avec l'en-tête :
`date;entreprise;poste;canal;lien;contact;statut;date_derniere_action;prochaine_action;notes`

- `canal` : site d'annonces, site de l'entreprise, candidature spontanée, réseau, recruteur, salon, France Travail…
- `statut` : `a_postuler`, `envoyee`, `relancee`, `entretien`, `offre`, `refus`, `abandon`.
- `prochaine_action` : date de l'entretien, date limite pour répondre à une offre, ou date de retour annoncée.
- Dates au format `AAAA-MM-JJ`. Exemple : `exemples/candidatures-exemple.csv`. Les colonnes en plus sont conservées.

## Déroulé

1. **Pas encore de fichier** : crée-le à partir de ce que l'utilisateur raconte (e-mails de confirmation collés, liste en vrac, captures), une ligne par candidature.
2. **Ajouter / mettre à jour** quand l'utilisateur dit « j'ai postulé chez X », « Y m'a appelé pour un entretien jeudi », « refus de Z » :
   ```
   python3 scripts/suivi.py ajouter candidatures.csv --entreprise "X" --poste "Y" --canal "site d'annonces" [--lien URL] [--contact "Nom"]
   python3 scripts/suivi.py maj candidatures.csv --entreprise "Y" --statut entretien --prochaine 2027-01-21 --notes "entretien manager 10h"
   ```
   Le script signale les doublons et garde un historique daté dans `notes`.
3. **Point du jour** :
   `python3 scripts/suivi.py point candidatures.csv` (ou simplement `suivi.py candidatures.csv`)
   Il liste : relances dues (envoyée sans réponse depuis 10 jours ouvrés, jours fériés exclus ; entretien sans nouvelles), entretiens à venir, offres en attente de réponse, candidatures « à postuler » qui traînent, statistiques par canal et conseils tirés des chiffres de l'utilisateur.
   Pour chaque relance due, propose le message (modèles 8 à 11 du skill `lettre-candidature`, s'il est installé). Pour chaque entretien, propose la préparation (skill `entretien-prep`).
4. **Tableau de bord** : `python3 scripts/suivi.py html candidatures.csv` (à faire, activité par semaine, entonnoir envoyées → réponses → entretiens → offres, résultats par canal, liste complète).
5. **Agenda** : `python3 scripts/suivi.py ics candidatures.csv` crée un fichier à importer dans Google Agenda, Outlook ou Calendrier (entretiens, relances à date, dates limites d'offre).
6. **Bilan mensuel** : `python3 scripts/suivi.py bilan candidatures.csv --mois 2027-01 --md bilan.md` : candidatures du mois, suivi des précédentes, résultats par canal, pistes pour le mois suivant. Il peut servir de justificatif de recherche active, avec les e-mails envoyés et les réponses reçues.

## Rythme conseillé
Mieux vaut 5 candidatures ciblées par semaine que 30 envois génériques. Le réseau et les candidatures spontanées répondent souvent mieux que les sites d'annonces : le script le vérifie sur les chiffres de l'utilisateur.

## Confidentialité
Le fichier contient des noms de contacts : il reste sur l'ordinateur de l'utilisateur. Ne le partage pas et ne l'envoie nulle part sans sa demande.
