#!/usr/bin/env python3
"""Diagnostic personnalisé de la réforme de la facturation électronique, plan d'action daté et rappels d'agenda.

Usage :
  python3 diagnostic.py reponses.json [--date AAAA-MM-JJ] [--md diagnostic.md] [--ics reforme.ics]
Modèle de réponses : exemples/reponses-exemple.json. Règles à jour au 16/12/2026.
Bibliothèque standard uniquement.
"""
from __future__ import annotations

import argparse
import json
import sys
import uuid
from datetime import date, datetime, timedelta, timezone

RECEPTION = date(2026, 9, 1)
EMISSION = date(2027, 9, 1)
MAJ = "16/12/2026"


def mois_fr(d: date) -> str:
    m = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
    return f"{d.day}{'er' if d.day == 1 else ''} {m[d.month - 1]} {d.year}"


def periodes_ereporting(regime: str, debut: date, n: int = 3) -> list[tuple[str, date]]:
    """Premières périodes d'e-reporting et date limite approximative (fin de la fenêtre du 25 au 30)."""
    res = []
    if regime == "franchise":  # bimestres civils, dépôt du 25 au 30 du mois suivant
        mois = debut.month if debut.month % 2 == 1 else debut.month - 1
        an = debut.year
        for _ in range(n):
            fin_m = mois + 1
            lim_m, lim_a = (fin_m + 1, an) if fin_m < 12 else (1, an + 1)
            libelle = f"{['jan', 'fév', 'mars', 'avr', 'mai', 'juin', 'juil', 'août', 'sept', 'oct', 'nov', 'déc'][mois - 1]}-" \
                      f"{['jan', 'fév', 'mars', 'avr', 'mai', 'juin', 'juil', 'août', 'sept', 'oct', 'nov', 'déc'][fin_m - 1]} {an}"
            res.append((libelle, date(lim_a, lim_m, 25)))
            mois += 2
            if mois > 12:
                mois, an = mois - 12, an + 1
    else:  # redevable : rythme lié aux déclarations de TVA (mensuel ou trimestriel)
        res.append(("selon ta périodicité de TVA (mensuelle ou trimestrielle)", date(2027, 10, 25)))
    return res


def diagnostiquer(r: dict, auj: date) -> tuple[str, list[tuple[date, str]]]:
    regime = r.get("regime_tva", "franchise")
    cl = r.get("clients") or {}
    p_ent, p_part, p_etr, p_pub = (float(cl.get(k, 0) or 0) for k in ("entreprises_fr", "particuliers", "etranger", "public"))
    total = p_ent + p_part + p_etr + p_pub or 100
    fe = float(r.get("factures_emises_par_mois") or 0)
    fr_ = float(r.get("factures_recues_par_mois") or 0)
    pa = r.get("plateforme_reception")
    outil = (r.get("outil_actuel") or "").lower()
    services = r.get("activite", "services") in ("services", "mixte")
    j_emission = (EMISSION - auj).days

    md = [f"# Ton diagnostic facture électronique\n", f"_Établi le {auj:%d/%m/%Y}, règles à jour au {MAJ}._\n"]
    md.append(f"**Compte à rebours : {j_emission} jours** avant l'émission obligatoire du {mois_fr(EMISSION)}.\n" if j_emission > 0
              else "**L'émission électronique est obligatoire pour toi depuis le 1er septembre 2027.**\n")

    md.append("## 1. Déjà obligatoire : recevoir tes factures fournisseurs\n")
    if auj >= RECEPTION:
        if pa is True:
            md.append("✅ Tu as une plateforme agréée pour recevoir : tu es en règle. Vérifie qu'elle est bien inscrite "
                      "dans l'annuaire pour ton SIREN (elle le fait en général pour toi).\n")
        else:
            md.append("⚠️ **À faire maintenant.** Depuis le 1er septembre 2026, toute entreprise assujettie à la TVA, "
                      "**même en franchise**, doit pouvoir recevoir des factures électroniques via une plateforme agréée (PA). "
                      "Beaucoup d'offres sont gratuites pour la réception. Sans PA, l'amende est de 500 € après mise en demeure, "
                      "puis 1 000 € par trimestre sans régularisation. Pas d'amende pour une première infraction régularisée vite.\n")
    md.append(f"Tu reçois environ {fr_:g} facture(s) par mois : elles arriveront dans ta PA au lieu de ta boîte mail, "
              "au fur et à mesure que tes fournisseurs basculent.\n" if fr_ else "")

    md.append("## 2. Ce qui change pour toi le 1er septembre 2027\n")
    md.append("| Tes ventes | Part | Volume / mois | À partir du 01/09/2027 |\n|---|---|---|---|")
    lignes = [
        ("Entreprises en France (B2B)", p_ent, "**Facture électronique** via ta PA (Factur-X, UBL ou CII). Le PDF par e-mail ne suffit plus."),
        ("Particuliers (B2C)", p_part, "**E-reporting** : montants agrégés transmis par ta PA. Tu continues à faire des factures/notes classiques."),
        ("Clients à l'étranger", p_etr, "**E-reporting** des données de transaction via ta PA."),
        ("Administrations (B2G)", p_pub, "Déjà via Chorus Pro, inchangé (ta PA peut s'y connecter)."),
    ]
    for lib, part, quoi in lignes:
        if part:
            vol = fe * part / total
            md.append(f"| {lib} | {part / total * 100:.0f} % | {'≈ %.0f' % vol if vol >= 1 else 'moins de 1'} | {quoi} |")
    md.append("")
    if p_part or p_etr:
        if regime == "franchise":
            md.append("**Rythme de l'e-reporting en franchise : tous les deux mois** (bimestres civils), dépôt entre le 25 et le 30 "
                      "du mois suivant. En pratique, ta plateforme le fait si tu y enregistres tes ventes.\n")
            for lib, lim in periodes_ereporting(regime, EMISSION):
                md.append(f"- Période {lib} : à transmettre vers le {lim:%d/%m/%Y}")
            md.append("")
        else:
            md.append("**Redevable** : l'e-reporting suit le rythme de tes déclarations de TVA. Attention, le régime simplifié "
                      "de TVA disparaît le 1er janvier 2027 : tes déclarations passent en CA3 mensuelles ou trimestrielles.\n")
    if services:
        md.append("Tu vends des **prestations de services** : selon ta situation, ta PA transmettra aussi les **données d'encaissement** "
                  "(dates et montants payés). Choisis une PA qui se connecte à ta banque.\n")

    md.append("## 3. Ton plan d'action\n")
    etapes = []

    def etape(quand: date, quoi: str):
        etapes.append((max(quand, auj), quoi))

    if pa is not True and auj >= RECEPTION:
        etape(auj + timedelta(days=7), "Ouvrir une plateforme agréée (offre gratuite) pour recevoir tes factures fournisseurs")
    etape(date(2027, 3, 31), "Comparer 2 ou 3 plateformes agréées avec la grille ci-dessous (prix, e-reporting, lien bancaire, export)")
    etape(date(2027, 5, 31), "Choisir ta plateforme pour émettre (souvent la même que pour recevoir) et y créer ton compte")
    if p_ent:
        etape(date(2027, 6, 30), "Collecter le SIREN de chaque client entreprise et mettre à jour ton modèle de facture "
                                 "(SIREN client, catégorie LB/PS, adresse de livraison)")
    if "word" in outil or "excel" in outil or "rien" in outil or not outil:
        etape(date(2027, 6, 30), "Abandonner Word/Excel pour la facturation : créer tes factures dans ta plateforme ou un logiciel relié")
    etape(date(2027, 7, 31), "Faire une facture test et vérifier l'annuaire (ton SIREN est-il rattaché à ta plateforme ?)")
    if p_part or p_etr:
        etape(date(2027, 8, 31), "Paramétrer l'e-reporting (ventes aux particuliers / étranger) et le lien avec ton compte bancaire")
    etape(EMISSION, "Bascule : toutes les factures B2B France passent par ta plateforme agréée")
    if (p_part or p_etr) and regime == "franchise":
        etape(date(2027, 11, 25), "Vérifier que la 1re transmission d'e-reporting (sept-oct 2027) est bien partie")
    etapes.sort()
    for i, (quand, quoi) in enumerate(etapes, 1):
        md.append(f"{i}. **Avant le {quand:%d/%m/%Y}** — {quoi}")
    md.append("")

    md.append("## 4. Grille pour choisir ta plateforme\n")
    md.append("Liste officielle des plateformes agréées : impots.gouv.fr, rubrique « Facturation électronique ». "
              "Note chaque critère de 0 à 2 pour 2 ou 3 plateformes.\n")
    md.append("| Critère | Pourquoi c'est important pour toi | PA n° 1 | PA n° 2 | PA n° 3 |\n|---|---|---|---|---|")
    crit = [
        ("Immatriculée (liste officielle)", "sinon c'est un logiciel qui passe par une PA partenaire : vérifie laquelle"),
        ("Prix pour ton volume", f"≈ {fe:g} factures émises et {fr_:g} reçues par mois"),
        ("Réception simple", "consulter, télécharger, exporter les factures reçues"),
        ("Création de factures intégrée", "utile si tu factures aujourd'hui sous Word/Excel" if ("word" in outil or "excel" in outil) else "ou import depuis ton outil actuel"),
        ("E-reporting automatique", "indispensable : tu as des particuliers ou des clients étrangers" if (p_part or p_etr) else "peu utile pour toi"),
        ("Lien bancaire / données de paiement", "prestations de services : encaissements à transmettre" if services else "rapprochement des paiements"),
        ("Livre des recettes automatique", "obligatoire pour un micro-entrepreneur"),
        ("Export complet et réversibilité", "pouvoir changer de plateforme sans perdre ton historique"),
    ]
    for c, pourquoi in crit:
        md.append(f"| {c} | {pourquoi} |  |  |  |")
    md.append("")

    md.append("## 5. Les sanctions qui te concernent vraiment\n")
    if p_ent:
        md.append("- Facture B2B non émise en électronique (après le 01/09/2027) : 50 € par facture, plafond 15 000 € par an.")
    if p_part or p_etr:
        md.append("- E-reporting non transmis : 500 € par transmission manquée, plafond 15 000 € par an.")
    md.append("- Pas de plateforme pour recevoir : 500 € après mise en demeure, puis 1 000 € par trimestre.")
    md.append("- **Première infraction** régularisée spontanément ou dans les 30 jours suivant la demande de l'administration : pas d'amende.\n")
    md.append("_Cas complexes (export, autoliquidation, sous-traitance BTP, marketplace) : fais valider par un professionnel._")

    rappels = [(q, f"Facture électronique : {quoi}") for q, quoi in etapes]
    return "\n".join(md) + "\n", rappels


def ics(evts: list[tuple[date, str]]) -> str:
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Atelier Agentik//facture-electronique-2027//FR", "CALSCALE:GREGORIAN"]
    for d, t in evts:
        out += ["BEGIN:VEVENT", f"UID:{uuid.uuid4()}@facture-electronique-2027", f"DTSTAMP:{now}",
                f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}",
                "SUMMARY:" + t.replace(",", "\\,").replace(";", "\\;"),
                "BEGIN:VALARM", "TRIGGER:-P3D", "ACTION:DISPLAY", "DESCRIPTION:Rappel", "END:VALARM", "END:VEVENT"]
    out.append("END:VCALENDAR")
    return "\r\n".join(out) + "\r\n"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("reponses")
    p.add_argument("--date", type=date.fromisoformat, default=date.today())
    p.add_argument("--md")
    p.add_argument("--ics")
    a = p.parse_args()
    with open(a.reponses, encoding="utf-8") as f:
        r = json.load(f)
    md, rappels = diagnostiquer(r, a.date)
    print(md)
    if a.md:
        with open(a.md, "w", encoding="utf-8") as f:
            f.write(md)
    if a.ics:
        with open(a.ics, "w", encoding="utf-8", newline="") as f:
            f.write(ics(rappels))
        print(f"Rappels d'agenda : {a.ics} ({len(rappels)} étapes)")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # accents et symboles lisibles aussi sous Windows
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
