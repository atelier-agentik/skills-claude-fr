# Skills Claude gratuits, en français

Des **skills** prêts à installer pour que Claude (et les assistants compatibles avec le format ouvert *Agent Skills*) t'aide vraiment au quotidien. Gratuits, en français, testés.

Proposés par **Atelier Agentik**.

| Skill | À quoi il sert |
|---|---|
| [`facture-electronique-2027`](skills/facture-electronique-2027) | Micro-entrepreneurs et indépendants : ce qui est déjà obligatoire (réception depuis le 1er septembre 2026), ce qui change le 1er septembre 2027 flux par flux, ton plan d'action daté avec rappels dans ton agenda, et une grille pour choisir ta plateforme agréée. |
| [`suivi-candidatures`](skills/suivi-candidatures) | Demandeurs d'emploi : ton tableau de candidatures tenu en une phrase, les relances à envoyer aujourd'hui (jours fériés exclus), un tableau de bord visuel, des rappels dans ton agenda et un bilan mensuel de tes démarches. |

## Installer en 2 minutes

**Claude.ai (offres gratuites et payantes)**
1. Active l'**exécution de code** dans les paramètres de Claude.
2. Télécharge le `.zip` du skill dans le dossier [`zips/`](zips) (bouton *Download raw file*).
3. Dans Claude : **Plugins → Ajouter → Importer un plugin** (ou **Personnaliser → Skills → + → Importer un skill**), puis choisis le zip.
4. Demande simplement : « Suis-je prêt pour la facture électronique ? » ou « Fais le point sur mes candidatures ».

**Claude Code**, en une commande :
```
/plugin install skills-fr --marketplace atelier-agentik/skills-claude-fr
```

**Claude Code, Cursor, Codex et autres agents** (via [skills.sh](https://skills.sh)) :
```
npx skills add atelier-agentik/skills-claude-fr
```

Ou copie simplement le dossier du skill dans `~/.claude/skills/`.

## Outils gratuits en ligne

- **[Simulateur micro-entreprise](https://atelier-agentik.github.io/outils/seuils-micro-entreprise.html)** : franchise de TVA, plafonds, cotisations, ACRE, ce qu'il te reste vraiment et la date à laquelle tu risques de passer un seuil.
- **[Calcul des pénalités de retard](https://atelier-agentik.github.io/outils/penalites-retard.html)** : pénalités au bon taux semestre par semestre, indemnité de 40 € et relance prête à copier.

Tout est calculé dans ton navigateur, rien n'est envoyé.

## Tu veux aller plus loin ?

Ces skills font partie de packs plus complets, à petit prix :

- **[Pack Micro-entreprise](https://atelieragentik.gumroad.com/l/apsmzb)** (5 €) : factures, devis et avoirs conformes vérifiés automatiquement, relances d'impayés avec calcul des pénalités, livre des recettes et alertes de seuils, en plus du diagnostic 2027.
- **[Pack Recherche d'emploi](https://atelieragentik.gumroad.com/l/zryxwz)** (prix libre, gratuit si tu cherches un emploi) : CV ciblé sur chaque offre, lettres sans formules creuses, préparation et simulation d'entretien, en plus du suivi.
- **[Kit serveur MCP payant](https://atelieragentik.gumroad.com/l/mgahk)** (9 €, en anglais) : pour les développeurs qui veulent être payés quand des agents IA utilisent leurs outils.

## Important

Ces skills aident à s'organiser et à rédiger : ils ne remplacent pas un expert-comptable ni un conseiller. Règles à jour au 16 décembre 2026 ; vérifie toujours sur service-public.gouv.fr ou impots.gouv.fr.

Licence : [CC BY 4.0](LICENSE). Tu peux les partager et les modifier en citant Atelier Agentik.
