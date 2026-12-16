#!/usr/bin/env python3
"""Point du jour sur les candidatures : relances dues, entretiens, statistiques par canal.

Usage : python3 suivi.py candidatures.csv [--date AAAA-MM-JJ] [--delai 10]
Bibliothèque standard uniquement.
"""
import argparse
import csv
import sys
from collections import defaultdict
from datetime import date, timedelta

STATUTS = {"a_postuler", "envoyee", "relancee", "entretien", "offre", "refus", "abandon"}


def jours_ouvres(d1, d2):
    n, d = 0, d1
    while d < d2:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return n


def pd(v):
    try:
        return date.fromisoformat((v or "").strip())
    except ValueError:
        return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("csv")
    p.add_argument("--date", type=date.fromisoformat, default=date.today())
    p.add_argument("--delai", type=int, default=10, help="jours ouvrés avant relance")
    a = p.parse_args()
    auj = a.date
    with open(a.csv, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    relances, entretiens, a_faire, erreurs = [], [], [], []
    stats = defaultdict(lambda: {"total": 0, "reponse": 0, "entretien": 0})
    semaine = 0
    for i, r in enumerate(rows, 2):
        st = (r.get("statut") or "").strip()
        if st not in STATUTS:
            erreurs.append(f"ligne {i} : statut inconnu {st!r}")
            continue
        d = pd(r.get("date"))
        der = pd(r.get("date_derniere_action")) or d
        nom = f"{r.get('entreprise', '?')} — {r.get('poste', '?')}"
        if st != "a_postuler":
            s = stats[(r.get("canal") or "autre").strip()]
            s["total"] += 1
            if st in ("entretien", "offre", "refus"):
                s["reponse"] += 1
            if st in ("entretien", "offre"):
                s["entretien"] += 1
            if d and (auj - d).days < 7:
                semaine += 1
        if st == "envoyee" and der and jours_ouvres(der, auj) >= a.delai:
            relances.append(f"{nom} (envoyée le {der.strftime('%d/%m')}, {jours_ouvres(der, auj)} jours ouvrés sans réponse)")
        if st == "relancee" and der and jours_ouvres(der, auj) >= a.delai:
            a_faire.append(f"{nom} : relancée le {der.strftime('%d/%m')} sans réponse → passer en 'abandon' ou tenter un autre contact")
        if st == "entretien":
            pa = pd(r.get("prochaine_action"))
            if pa and pa >= auj:
                entretiens.append(f"{pa.strftime('%d/%m')} : {nom} {('— ' + r['notes']) if r.get('notes') else ''}")
            elif der and jours_ouvres(der, auj) >= 5:
                relances.append(f"{nom} (entretien passé le {der.strftime('%d/%m')}, pas de nouvelles : relance polie)")
        if st == "a_postuler" and d and (auj - d).days >= 3:
            a_faire.append(f"{nom} : à postuler depuis {(auj - d).days} jours")
    print(f"Point du {auj.strftime('%d/%m/%Y')}")
    for titre, lst in (("Relances à envoyer", relances), ("Entretiens à venir (à préparer)", sorted(entretiens)), ("À traiter", a_faire)):
        print(f"\n{titre} :")
        print("\n".join(f"  - {x}" for x in lst) if lst else "  rien")
    tot = sum(s["total"] for s in stats.values())
    rep = sum(s["reponse"] for s in stats.values())
    ent = sum(s["entretien"] for s in stats.values())
    print(f"\nStatistiques : {tot} candidature(s) envoyée(s), {rep} réponse(s) ({100 * rep // max(1, tot)} %), {ent} entretien(s)")
    for canal, s in sorted(stats.items(), key=lambda kv: -kv[1]["total"]):
        print(f"  {canal:<25} {s['total']:>3} envoyées, {100 * s['reponse'] // max(1, s['total']):>3} % de réponses, {s['entretien']} entretien(s)")
    if semaine < 3:
        print(f"\nCette semaine : {semaine} candidature(s). Objectif conseillé : 5 candidatures ciblées.")
    if tot >= 15 and rep / tot < 0.1:
        print("Taux de réponse faible : retravaille le CV ciblé et privilégie les canaux qui répondent le mieux.")
    for e in erreurs:
        print("ERREUR :", e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
