---
name: facture-electronique-2027
description: Diagnostic personnalisé de la réforme de la facturation électronique pour une micro-entreprise ou un indépendant en France - ce qui est déjà obligatoire (réception depuis le 1er septembre 2026), ce qui change le 1er septembre 2027 flux par flux (facture électronique B2B, e-reporting des ventes aux particuliers et à l'étranger, données de paiement), calendrier d'e-reporting, plan d'action daté avec rappels d'agenda et grille pour choisir sa plateforme agréée. À utiliser quand l'utilisateur demande s'il est concerné, ce qu'il doit faire, quand, ou comment choisir sa plateforme.
---

# Facturation électronique 2026-2027 : diagnostic et plan d'action

Tu produis un **diagnostic personnalisé et un plan daté**, en langage simple. Les règles sont dans `references/reforme.md` (à jour au 16/12/2026) : lis-les avant de répondre. Si la date du jour est postérieure à juin 2027, préviens que des ajustements ont pu être publiés et invite à vérifier sur impots.gouv.fr.

## Déroulé

1. Pose ces questions **en un seul message** (l'utilisateur peut répondre en vrac) :
   - Statut (micro-entreprise, EI au réel, société) et régime de TVA (franchise ou redevable) ?
   - Activité : ventes, services ou les deux ?
   - Clients : part approximative d'entreprises françaises, de particuliers, de clients étrangers, d'administrations ?
   - Combien de factures émises et reçues par mois ?
   - Outil actuel de facturation (Word, Excel, logiciel, banque, rien) ?
   - As-tu déjà une plateforme agréée pour **recevoir** tes factures ?
2. Écris ses réponses au format de `exemples/reponses-exemple.json`, puis lance :
   `python3 scripts/diagnostic.py reponses.json --md diagnostic.md --ics reforme.ics`
3. Restitue le diagnostic (déjà obligatoire, ce qui change pour lui flux par flux, plan daté, grille de choix, sanctions qui le concernent) et propose le fichier `.ics` : chaque étape arrive dans son agenda avec un rappel 3 jours avant.
4. Sans exécution de code : suis la même structure à la main avec `references/reforme.md`.

## Règles

- Ne recommande aucune marque comme « la meilleure » : renvoie vers la liste officielle des plateformes agréées sur impots.gouv.fr et aide à comparer avec la grille.
- Ne dis jamais qu'un PDF par e-mail reste valable pour une facture B2B France après le 31 août 2027.
- Les ventes aux particuliers ne deviennent pas des factures électroniques : elles relèvent de l'**e-reporting**.
- La franchise en base ne dispense **ni** de la réception (depuis le 01/09/2026) **ni** de l'e-reporting (à partir du 01/09/2027).
- Situation complexe (export, autoliquidation, sous-traitance BTP, marketplace) : signale-la et recommande un professionnel.
- Pour mettre à jour ses modèles de facture (nouvelles mentions), le skill `facture-conforme` le fait automatiquement s'il est installé.
