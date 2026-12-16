---
name: suivi-candidatures
description: Tient le tableau de suivi des candidatures d'un demandeur d'emploi (offres, dates, statut, contacts, relances), indique chaque jour quelles relances envoyer et quels entretiens préparer, et produit un bilan de la recherche (taux de réponse, canaux qui marchent) utile aussi pour justifier sa recherche active. À utiliser pour organiser une recherche d'emploi ou faire le point.
---

# Suivi des candidatures

## Format du fichier

Un CSV `candidatures.csv` (séparateur `;`) avec l'en-tête :
`date;entreprise;poste;canal;lien;contact;statut;date_derniere_action;prochaine_action;notes`

- `canal` : site d'annonces, site de l'entreprise, candidature spontanée, réseau, recruteur, salon, France Travail…
- `statut` : `a_postuler`, `envoyee`, `relancee`, `entretien`, `offre`, `refus`, `abandon`.
- Dates au format `AAAA-MM-JJ`. Exemple : `exemples/candidatures-exemple.csv`.

## Déroulé

1. Si l'utilisateur n'a pas de fichier, crée-le à partir de ce qu'il te raconte (e-mails de confirmation collés, liste en vrac).
2. Pour ajouter ou mettre à jour une candidature, modifie la ligne et la date de dernière action.
3. Pour le point du jour :
   `python3 scripts/suivi.py candidatures.csv [--date AAAA-MM-JJ]`
   Le script liste les relances à faire (candidature envoyée sans réponse depuis 10 jours ouvrés ou plus, une seule relance par candidature), les entretiens à venir, les candidatures « à postuler » qui traînent, puis les statistiques.
4. Pour chaque relance due, propose le message (le skill `lettre-candidature` a les modèles, s'il est installé).
5. **Bilan mensuel** sur demande : nombre de candidatures, taux de réponse et d'entretien par canal, et 2-3 conseils concrets (ex. « tes candidatures via ton réseau obtiennent plus de réponses que les sites d'annonces : fais-en davantage »), tirés de ses propres chiffres. Ce tableau peut aussi servir à montrer ta recherche active à ton conseiller.

## Rythme conseillé
Mieux vaut 5 candidatures ciblées par semaine que 30 envois génériques. Le script signale une semaine trop vide ou un taux de réponse très faible.
