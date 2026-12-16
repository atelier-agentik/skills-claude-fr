#!/usr/bin/env python3
"""Suivi des candidatures : point du jour, ajout et mise à jour, bilan mensuel, tableau de bord, rappels d'agenda.

Usage :
  python3 suivi.py candidatures.csv [--date AAAA-MM-JJ] [--delai 10]           point du jour (comme la v1)
  python3 suivi.py point candidatures.csv [--date …] [--delai 10]
  python3 suivi.py ajouter candidatures.csv --entreprise "X" --poste "Y" [--canal "site d'annonces"]
          [--statut envoyee] [--date AAAA-MM-JJ] [--lien URL] [--contact "Nom"] [--prochaine AAAA-MM-JJ] [--notes "…"]
  python3 suivi.py maj candidatures.csv (--ligne N | --entreprise "X" [--poste "Y"]) [--statut …]
          [--date AAAA-MM-JJ] [--prochaine AAAA-MM-JJ] [--notes "…"]
  python3 suivi.py bilan candidatures.csv [--mois AAAA-MM] [--md bilan.md]       bilan du mois (pour toi ou ton conseiller)
  python3 suivi.py html candidatures.csv [--sortie tableau.html]                 tableau de bord
  python3 suivi.py ics candidatures.csv [--sortie rappels.ics]                   entretiens et relances dans l'agenda

Fichier CSV (séparateur ;) :
  date;entreprise;poste;canal;lien;contact;statut;date_derniere_action;prochaine_action;notes
statut : a_postuler, envoyee, relancee, entretien, offre, refus, abandon. Dates AAAA-MM-JJ.
Les colonnes supplémentaires sont conservées. Les jours ouvrés tiennent compte des jours fériés français.
Bibliothèque standard uniquement.
"""
from __future__ import annotations

import argparse
import csv
import html
import os
import sys
import uuid
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

COLONNES = ["date", "entreprise", "poste", "canal", "lien", "contact", "statut", "date_derniere_action", "prochaine_action", "notes"]
STATUTS = ["a_postuler", "envoyee", "relancee", "entretien", "offre", "refus", "abandon"]
LIB = {"a_postuler": "À postuler", "envoyee": "Envoyée", "relancee": "Relancée", "entretien": "Entretien", "offre": "Offre",
       "refus": "Refus", "abandon": "Abandon"}
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


# ------------------------------------------------------------------ dates
def paques(an: int) -> date:
    a, b, c = an % 19, an // 100, an % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    mois = (h + l_ - 7 * m + 114) // 31
    jour = (h + l_ - 7 * m + 114) % 31 + 1
    return date(an, mois, jour)


def feries(an: int) -> set[date]:
    p = paques(an)
    return {date(an, 1, 1), date(an, 5, 1), date(an, 5, 8), date(an, 7, 14), date(an, 8, 15), date(an, 11, 1),
            date(an, 11, 11), date(an, 12, 25), p + timedelta(days=1), p + timedelta(days=39), p + timedelta(days=50)}


def ouvre(d: date) -> bool:
    return d.weekday() < 5 and d not in feries(d.year)


def jours_ouvres(d1: date, d2: date) -> int:
    n, d = 0, d1
    while d < d2:
        d += timedelta(days=1)
        if ouvre(d):
            n += 1
    return n


def ajouter_ouvres(d: date, n: int) -> date:
    while n > 0:
        d += timedelta(days=1)
        if ouvre(d):
            n -= 1
    return d


def pd(v) -> date | None:
    try:
        return date.fromisoformat((v or "").strip()[:10])
    except ValueError:
        return None


def fr(d: date | None) -> str:
    return d.strftime("%d/%m/%Y") if d else ""


# ------------------------------------------------------------------ fichier
def lire(path: str) -> tuple[list[dict], list[str]]:
    if not os.path.exists(path):
        return [], COLONNES[:]
    with open(path, encoding="utf-8-sig", newline="") as f:
        sample = f.read(2048)
        f.seek(0)
        delim = ";" if sample.count(";") >= sample.count(",") else ","
        r = csv.DictReader(f, delimiter=delim)
        rows = [dict(x) for x in r]
        cols = list(r.fieldnames or COLONNES)
    for c in COLONNES:
        if c not in cols:
            cols.append(c)
    for row in rows:
        for c in cols:
            row[c] = (row.get(c) or "").strip()
    return rows, cols


def ecrire(path: str, rows: list[dict], cols: list[str]) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter=";", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def nom(r: dict) -> str:
    return f"{r.get('entreprise') or '?'} — {r.get('poste') or '?'}"


# ------------------------------------------------------------------ analyse
def analyser(rows: list[dict], auj: date, delai: int) -> dict:
    res = {"relances": [], "entretiens": [], "a_faire": [], "attente_offre": [], "erreurs": []}
    for i, r in enumerate(rows, 2):
        st = r["statut"]
        if st not in STATUTS:
            res["erreurs"].append(f"ligne {i} : statut inconnu « {st} » (attendu : {', '.join(STATUTS)})")
            continue
        d = pd(r["date"])
        if r["date"] and not d:
            res["erreurs"].append(f"ligne {i} : date illisible « {r['date']} » (format AAAA-MM-JJ)")
        der = pd(r["date_derniere_action"]) or d
        pa = pd(r["prochaine_action"])
        if st == "envoyee" and der:
            n = jours_ouvres(der, auj)
            if n >= delai:
                res["relances"].append({"ligne": i, "texte": f"{nom(r)} : envoyée le {fr(der)}, {n} jours ouvrés sans réponse → relance (modèle 8)",
                                        "contact": r["contact"]})
        if st == "relancee" and der and jours_ouvres(der, auj) >= delai:
            res["a_faire"].append(f"{nom(r)} : relancée le {fr(der)} sans réponse → passe en « abandon » ou essaie un autre contact (réseau, LinkedIn)")
        if st == "entretien":
            if pa and pa >= auj:
                res["entretiens"].append({"date": pa, "texte": f"{fr(pa)} (dans {(pa - auj).days} j) : {nom(r)}" + (f" — {r['notes']}" if r["notes"] else "")})
            elif pa and pa < auj and jours_ouvres(pa, auj) >= 1:
                n = jours_ouvres(pa, auj)
                if n <= 1:
                    res["a_faire"].append(f"{nom(r)} : entretien passé le {fr(pa)} → envoie le remerciement aujourd'hui (modèle 9), puis note la date de retour annoncée")
                elif n >= 5:
                    res["relances"].append({"ligne": i, "texte": f"{nom(r)} : entretien du {fr(pa)}, pas de nouvelles depuis {n} jours ouvrés → relance polie (modèle 10)",
                                            "contact": r["contact"]})
            elif not pa and der and jours_ouvres(der, auj) >= 5:
                res["relances"].append({"ligne": i, "texte": f"{nom(r)} : entretien (dernière action le {fr(der)}), pas de nouvelles → relance polie (modèle 10)",
                                        "contact": r["contact"]})
        if st == "offre":
            if pa and pa < auj:
                res["attente_offre"].append(f"{nom(r)} : offre reçue, date de réponse du {fr(pa)} dépassée → réponds ou mets à jour le statut aujourd'hui")
            else:
                res["attente_offre"].append(f"{nom(r)} : offre reçue" + (f", réponse à donner avant le {fr(pa)}" if pa else " → demande l'offre écrite et un délai de réflexion"))
        if st == "a_postuler" and d and (auj - d).days >= 3:
            res["a_faire"].append(f"{nom(r)} : à postuler depuis {(auj - d).days} jours" + (f" ({r['notes']})" if r["notes"] else ""))
        if st != "a_postuler" and not r["canal"]:
            res["erreurs"].append(f"ligne {i} : canal vide (utile pour savoir ce qui marche)")
    res["entretiens"].sort(key=lambda x: x["date"])
    return res


def stats(rows: list[dict], debut: date | None = None, fin: date | None = None) -> dict:
    par_canal = defaultdict(lambda: {"envoyees": 0, "reponses": 0, "entretiens": 0, "offres": 0})
    tot = Counter()
    for r in rows:
        st = r["statut"]
        d = pd(r["date"])
        if st in ("a_postuler", "") or st not in STATUTS:
            continue
        if debut and (not d or d < debut or d > fin):
            continue
        c = par_canal[r["canal"] or "autre"]
        c["envoyees"] += 1
        tot["envoyees"] += 1
        if st in ("entretien", "offre", "refus"):
            c["reponses"] += 1
            tot["reponses"] += 1
        if st in ("entretien", "offre") or "entretien" in r["notes"].lower():
            c["entretiens"] += 1
            tot["entretiens"] += 1
        if st == "offre":
            c["offres"] += 1
            tot["offres"] += 1
    return {"total": dict(tot), "canaux": dict(par_canal)}


def pct(a: int, b: int) -> int:
    return round(100 * a / b) if b else 0


def conseils(rows: list[dict], auj: date) -> list[str]:
    s = stats(rows)
    t = s["total"]
    out = []
    semaine = sum(1 for r in rows if r["statut"] not in ("a_postuler",) and (d := pd(r["date"])) and 0 <= (auj - d).days < 7)
    if semaine < 3:
        out.append(f"Cette semaine : {semaine} candidature(s). Objectif conseillé : 5 candidatures ciblées.")
    env = t.get("envoyees", 0)
    if env >= 15 and pct(t.get("reponses", 0), env) < 10:
        out.append("Taux de réponse faible (moins de 10 %) : retravaille le CV ciblé (skill cv-cible) et privilégie les canaux qui répondent.")
    if env >= 10 and t.get("reponses", 0) >= 3 and t.get("entretiens", 0) == 0:
        out.append("Des réponses mais pas d'entretien : tes candidatures sont lues, vérifie l'adéquation au poste et la lettre.")
    canaux = [(c, v) for c, v in s["canaux"].items() if v["envoyees"] >= 3]
    if len(canaux) >= 2:
        meilleur = max(canaux, key=lambda cv: cv[1]["reponses"] / cv[1]["envoyees"])
        pire = min(canaux, key=lambda cv: cv[1]["reponses"] / cv[1]["envoyees"])
        if meilleur[0] != pire[0] and meilleur[1]["reponses"] / meilleur[1]["envoyees"] > pire[1]["reponses"] / pire[1]["envoyees"]:
            out.append(f"Le canal « {meilleur[0]} » répond le mieux ({pct(meilleur[1]['reponses'], meilleur[1]['envoyees'])} %) "
                       f"contre {pct(pire[1]['reponses'], pire[1]['envoyees'])} % pour « {pire[0]} » : consacres-y plus de temps.")
    spont = sum(1 for r in rows if "spontan" in r["canal"].lower())
    reseau = sum(1 for r in rows if "réseau" in r["canal"].lower() or "reseau" in r["canal"].lower() or "coopt" in r["canal"].lower())
    if env >= 10 and spont + reseau == 0:
        out.append("Aucune candidature spontanée ni via le réseau : une bonne partie des postes ne sont jamais publiés, essaies-en quelques-unes.")
    return out


# ------------------------------------------------------------------ commandes
def dans_le_futur(rows: list[dict], auj: date) -> str:
    """Avertit quand des candidatures sont datées après la date du point (fichier d'exemple, faute de frappe)."""
    n = sum(1 for r in rows if (pd(r.get("date")) or auj) > auj)
    if not n:
        return ""
    return (f"Note : {n} candidature(s) datée(s) après le {fr(auj)}. Vérifie les dates, ou ajoute --date AAAA-MM-JJ "
            "pour faire le point à une autre date (le fichier d'exemple se lit avec --date 2027-01-20).")


def cmd_point(a) -> int:
    rows, _ = lire(a.csv)
    if not rows:
        print("Fichier vide ou absent. Ajoute une candidature avec : suivi.py ajouter fichier.csv --entreprise … --poste …")
        return 1
    auj = a.date
    r = analyser(rows, auj, a.delai)
    print(f"Point du {fr(auj)}")
    blocs = [("Relances à envoyer", [x["texte"] + (f" (contact : {x['contact']})" if x["contact"] else "") for x in r["relances"]]),
             ("Entretiens à venir (à préparer avec entretien-prep)", [x["texte"] for x in r["entretiens"]]),
             ("Offres en cours", r["attente_offre"]), ("À traiter", r["a_faire"])]
    for titre, lst in blocs:
        print(f"\n{titre} :")
        print("\n".join(f"  - {x}" for x in lst) if lst else "  rien")
    s = stats(rows)
    t = s["total"]
    env = t.get("envoyees", 0)
    print(f"\nStatistiques : {env} candidature(s) envoyée(s), {t.get('reponses', 0)} réponse(s) ({pct(t.get('reponses', 0), env)} %), "
          f"{t.get('entretiens', 0)} entretien(s), {t.get('offres', 0)} offre(s)")
    for canal, v in sorted(s["canaux"].items(), key=lambda kv: -kv[1]["envoyees"]):
        print(f"  {canal:<26} {v['envoyees']:>3} envoyées, {pct(v['reponses'], v['envoyees']):>3} % de réponses, {v['entretiens']} entretien(s)")
    for c in conseils(rows, auj):
        print("\n" + c)
    for e in r["erreurs"]:
        print("À CORRIGER :", e)
    if (n := dans_le_futur(rows, auj)):
        print("\n" + n)
    return 0


def trouver(rows: list[dict], a) -> int:
    if a.ligne:
        idx = a.ligne - 2
        if not 0 <= idx < len(rows):
            raise SystemExit(f"Ligne {a.ligne} introuvable (le fichier a {len(rows)} candidature(s), lignes 2 à {len(rows) + 1}).")
        return idx
    ent = (a.entreprise or "").lower()
    pos = (a.poste or "").lower()
    cands = [i for i, r in enumerate(rows) if ent in r["entreprise"].lower() and pos in r["poste"].lower()]
    if not cands:
        raise SystemExit(f"Aucune candidature ne correspond à « {a.entreprise} {a.poste or ''} ».")
    if len(cands) > 1:
        raise SystemExit("Plusieurs candidatures correspondent, précise --poste ou --ligne :\n" +
                         "\n".join(f"  ligne {i + 2} : {nom(rows[i])} ({LIB.get(rows[i]['statut'], rows[i]['statut'])})" for i in cands))
    return cands[0]


def cmd_ajouter(a) -> int:
    rows, cols = lire(a.csv)
    if a.statut not in STATUTS:
        raise SystemExit(f"Statut inconnu : {a.statut}")
    doublon = [r for r in rows if r["entreprise"].lower() == a.entreprise.lower() and r["poste"].lower() == a.poste.lower()
               and r["statut"] not in ("refus", "abandon")]
    if doublon:
        print(f"Attention : tu as déjà une candidature en cours pour {a.entreprise} — {a.poste} (statut : {LIB[doublon[0]['statut']]}).")
    d = a.date.isoformat()
    row = {c: "" for c in cols}
    row.update({"date": d, "entreprise": a.entreprise, "poste": a.poste, "canal": a.canal or "", "lien": a.lien or "",
                "contact": a.contact or "", "statut": a.statut, "date_derniere_action": d,
                "prochaine_action": a.prochaine.isoformat() if a.prochaine else "", "notes": a.notes or ""})
    rows.append(row)
    ecrire(a.csv, rows, cols)
    rel = ajouter_ouvres(a.date, 10)
    print(f"Ajouté (ligne {len(rows) + 1}) : {nom(row)} — {LIB[a.statut]}"
          + (f". Relance prévue le {fr(rel)} sans réponse." if a.statut == "envoyee" else "."))
    return 0


def cmd_maj(a) -> int:
    rows, cols = lire(a.csv)
    i = trouver(rows, a)
    r = rows[i]
    avant = r["statut"]
    if a.statut:
        if a.statut not in STATUTS:
            raise SystemExit(f"Statut inconnu : {a.statut}")
        r["statut"] = a.statut
    r["date_derniere_action"] = a.date.isoformat()
    if a.prochaine is not None:
        r["prochaine_action"] = a.prochaine.isoformat() if a.prochaine else ""
    if a.notes:
        r["notes"] = (r["notes"] + " | " if r["notes"] else "") + f"{a.date:%d/%m} {a.notes}"
    ecrire(a.csv, rows, cols)
    print(f"Mis à jour (ligne {i + 2}) : {nom(r)} — {LIB.get(avant, avant)} → {LIB.get(r['statut'], r['statut'])}"
          + (f", prochaine action le {fr(pd(r['prochaine_action']))}" if r["prochaine_action"] else ""))
    if r["statut"] == "entretien" and r["prochaine_action"]:
        print("Prépare-le avec le skill entretien-prep. Après l'entretien : remerciement dans les 24 h.")
    if r["statut"] == "refus":
        print("Courage. Une réponse courte pour garder le contact et demander un retour (modèle 11) peut servir pour la suite.")
    return 0


def cmd_bilan(a) -> int:
    rows, _ = lire(a.csv)
    an, m = (int(x) for x in a.mois.split("-"))
    debut = date(an, m, 1)
    fin = (date(an + (m == 12), m % 12 + 1, 1) - timedelta(days=1))
    du_mois = [r for r in rows if (d := pd(r["date"])) and debut <= d <= fin and r["statut"] != "a_postuler"]
    actions = [r for r in rows if (d := pd(r["date_derniere_action"])) and debut <= d <= fin and r not in du_mois
               and r["statut"] != "a_postuler"]
    s = stats(rows, debut, fin)
    t = s["total"]
    L = [f"# Bilan de recherche d'emploi — {MOIS[m - 1]} {an}", "",
         f"- **{t.get('envoyees', 0)} candidature(s) envoyée(s)** du {fr(debut)} au {fr(fin)}",
         f"- {t.get('reponses', 0)} réponse(s) obtenue(s), {t.get('entretiens', 0)} entretien(s), {t.get('offres', 0)} offre(s)",
         f"- {len(actions)} autre(s) action(s) de suivi (relances, entretiens, réponses) sur des candidatures antérieures", ""]
    if du_mois:
        L += ["## Candidatures du mois", "", "| Date | Entreprise | Poste | Canal | Statut actuel |", "|---|---|---|---|---|"]
        for r in sorted(du_mois, key=lambda r: r["date"]):
            L.append(f"| {fr(pd(r['date']))} | {r['entreprise']} | {r['poste']} | {r['canal']} | {LIB.get(r['statut'], r['statut'])} |")
        L.append("")
    if actions:
        L += ["## Suivi des candidatures précédentes", "", "| Date | Entreprise | Poste | Statut | Notes |", "|---|---|---|---|---|"]
        for r in sorted(actions, key=lambda r: r["date_derniere_action"]):
            L.append(f"| {fr(pd(r['date_derniere_action']))} | {r['entreprise']} | {r['poste']} | {LIB.get(r['statut'], r['statut'])} | {r['notes']} |")
        L.append("")
    if s["canaux"]:
        L += ["## Par canal", "", "| Canal | Envoyées | Réponses | Entretiens |", "|---|---|---|---|"]
        for c, v in sorted(s["canaux"].items(), key=lambda kv: -kv[1]["envoyees"]):
            L.append(f"| {c} | {v['envoyees']} | {v['reponses']} ({pct(v['reponses'], v['envoyees'])} %) | {v['entretiens']} |")
        L.append("")
    cs = conseils(rows, min(fin, date.today()))
    if cs:
        L += ["## Pistes pour le mois prochain", ""] + [f"- {c}" for c in cs] + [""]
    L += ["_Document établi à partir de mon tableau de suivi. Il peut servir de justificatif de recherche active, "
          "avec les e-mails de candidature et les réponses reçues._"]
    texte = "\n".join(L)
    if a.md:
        with open(a.md, "w", encoding="utf-8") as f:
            f.write(texte + "\n")
        print(f"Bilan écrit : {a.md}")
    else:
        print(texte)
    return 0


def cmd_html(a) -> int:
    rows, _ = lire(a.csv)
    auj = a.date
    r = analyser(rows, auj, a.delai)
    s = stats(rows)
    t = s["total"]
    env = t.get("envoyees", 0)
    # activité par semaine (12 dernières semaines)
    lundi = auj - timedelta(days=auj.weekday())
    semaines = [lundi - timedelta(weeks=k) for k in range(11, -1, -1)]
    par_sem = Counter()
    for x in rows:
        d = pd(x["date"])
        if d and x["statut"] != "a_postuler":
            par_sem[d - timedelta(days=d.weekday())] += 1
    mx = max([par_sem[w] for w in semaines] + [5])
    barres = "".join(f'<div class="b"><em>{par_sem[w] or ""}</em><i style="height:{par_sem[w] / mx * 110:.0f}px"></i><span>{w:%d/%m}</span></div>'
                     for w in semaines)
    entonnoir = [("Envoyées", env), ("Réponses", t.get("reponses", 0)), ("Entretiens", t.get("entretiens", 0)), ("Offres", t.get("offres", 0))]
    fun = "".join(f'<div class="f"><span>{k}</span><div class="fb"><i style="width:{pct(v, env) if env else 0}%"></i></div><b>{v}</b></div>' for k, v in entonnoir)
    canaux = "".join(f"<tr><td>{html.escape(c)}</td><td class=n>{v['envoyees']}</td><td class=n>{pct(v['reponses'], v['envoyees'])} %</td><td class=n>{v['entretiens']}</td></tr>"
                     for c, v in sorted(s["canaux"].items(), key=lambda kv: -kv[1]["envoyees"]))
    todo = ([("rel", x["texte"]) for x in r["relances"]] + [("ent", x["texte"]) for x in r["entretiens"]]
            + [("off", x) for x in r["attente_offre"]] + [("faire", x) for x in r["a_faire"]])
    todo_h = "".join(f'<li class="{c}">{html.escape(x)}</li>' for c, x in todo) or '<li class="ok">Rien d\'urgent aujourd\'hui.</li>'
    lignes = "".join(
        f"<tr><td class=nw>{fr(pd(x['date']))}</td><td><b>{html.escape(x['entreprise'])}</b></td><td>"
        + (f'<a href="{html.escape(x["lien"])}">{html.escape(x["poste"])}</a>' if x["lien"].startswith("http") else html.escape(x["poste"]))
        + f"</td><td>{html.escape(x['canal'])}</td><td><span class='s {x['statut']}'>{LIB.get(x['statut'], x['statut'])}</span></td>"
        f"<td class=nw>{fr(pd(x['prochaine_action']))}</td><td>{html.escape(x['notes'])}</td></tr>"
        for x in sorted(rows, key=lambda x: x["date"], reverse=True))
    conseils_h = "".join(f"<li>{html.escape(c)}</li>" for c in conseils(rows, auj))
    page = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mes candidatures — {fr(auj)}</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f2f3f7;font-family:"Segoe UI",Calibri,Arial,sans-serif;color:#1b1d24;font-size:14px}}
.w{{max-width:1100px;margin:0 auto;padding:26px 18px}}h1{{margin:0 0 4px;font-size:26px}}.sub{{color:#666b78;margin-bottom:18px}}
.k{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}.c{{background:#fff;border-radius:12px;padding:14px 16px;box-shadow:0 1px 3px rgba(0,0,0,.06)}}
.k small{{display:block;color:#666b78;font-size:11px;text-transform:uppercase;letter-spacing:.06em}}.k b{{font-size:26px}}
.g{{display:grid;grid-template-columns:1.1fr .9fr;gap:12px;margin-top:12px}}h2{{font-size:15px;margin:0 0 10px}}
.bars{{display:flex;gap:6px;align-items:flex-end;height:150px}}.b{{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%}}
.b i{{display:block;width:100%;background:#3b5bdb;border-radius:5px 5px 2px 2px;min-height:2px}}.b span{{font-size:10px;color:#777;margin-top:4px}}.b em{{font-size:11px;font-style:normal;color:#444}}
.f{{display:grid;grid-template-columns:90px 1fr 34px;gap:8px;align-items:center;margin:8px 0}}.fb{{background:#eceef4;border-radius:6px;height:14px}}
.fb i{{display:block;height:100%;background:#3b5bdb;border-radius:6px}}.f b{{text-align:right}}
ul.todo{{list-style:none;padding:0;margin:0}}.todo li{{padding:8px 10px;border-radius:8px;margin:5px 0;background:#f4f5f9}}
.todo .rel{{background:#fff4e0}}.todo .ent{{background:#e6f0ff}}.todo .off{{background:#e5f6ea}}.todo .ok{{background:#e5f6ea}}
table{{width:100%;border-collapse:collapse}}th{{text-align:left;font-size:11px;text-transform:uppercase;color:#666b78;padding:7px 8px;border-bottom:2px solid #1b1d24}}
td{{padding:7px 8px;border-bottom:1px solid #e6e8ee;vertical-align:top}}.n{{text-align:right}}.nw{{white-space:nowrap}}a{{color:#3b5bdb}}
.s{{display:inline-block;border-radius:10px;padding:1px 9px;font-size:12px;background:#eceef4;white-space:nowrap}}.s.envoyee{{background:#e6f0ff}}.s.relancee{{background:#fff4e0}}
.s.entretien{{background:#e8e3ff}}.s.offre{{background:#d8f5e1;font-weight:600}}.s.refus,.s.abandon{{background:#f3f3f3;color:#888}}.s.a_postuler{{background:#fdf2c4}}
.full{{margin-top:12px}}@media(max-width:760px){{.k{{grid-template-columns:1fr 1fr}}.g{{grid-template-columns:1fr}}}}
</style></head><body><div class="w"><h1>Mes candidatures</h1><div class="sub">Point du {fr(auj)}</div>
<div class="k"><div class="c"><small>Envoyées</small><b>{env}</b></div><div class="c"><small>Taux de réponse</small><b>{pct(t.get('reponses', 0), env)} %</b></div>
<div class="c"><small>Entretiens</small><b>{t.get('entretiens', 0)}</b></div><div class="c"><small>Offres</small><b>{t.get('offres', 0)}</b></div></div>
<div class="g"><div class="c"><h2>À faire</h2><ul class="todo">{todo_h}</ul>{f'<h2 style="margin-top:14px">Conseils</h2><ul>{conseils_h}</ul>' if conseils_h else ''}</div>
<div class="c"><h2>Candidatures par semaine</h2><div class="bars">{barres}</div><h2 style="margin-top:16px">Entonnoir</h2>{fun}
<h2 style="margin-top:16px">Par canal</h2><table><tr><th>Canal</th><th class=n>Env.</th><th class=n>Rép.</th><th class=n>Entr.</th></tr>{canaux}</table></div></div>
<div class="c full"><h2>Toutes les candidatures</h2><table><tr><th>Date</th><th>Entreprise</th><th>Poste</th><th>Canal</th><th>Statut</th><th>Prochaine action</th><th>Notes</th></tr>{lignes}</table></div>
</div></body></html>"""
    sortie = a.sortie or os.path.splitext(a.csv)[0] + "-tableau.html"
    with open(sortie, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Tableau de bord : {sortie}")
    return 0


def cmd_ics(a) -> int:
    rows, _ = lire(a.csv)
    auj = a.date
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    def esc(t):
        return str(t).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
    ev = []
    for r in rows:
        pa = pd(r["prochaine_action"])
        der = pd(r["date_derniere_action"]) or pd(r["date"])
        if r["statut"] == "entretien" and pa and pa >= auj:
            ev.append((pa, f"Entretien — {nom(r)}", "Prépare-le avec entretien-prep. Remerciement dans les 24 h après."))
        elif r["statut"] == "envoyee" and der:
            j = max(ajouter_ouvres(der, a.delai), auj)
            ev.append((j, f"Relancer — {nom(r)}", f"Candidature du {fr(der)} sans réponse. Modèle 8 du skill lettre-candidature."
                       + (f" Contact : {r['contact']}" if r["contact"] else "")))
        elif r["statut"] == "offre" and pa and pa >= auj:
            ev.append((pa, f"Répondre à l'offre — {nom(r)}", "Date limite de réponse."))
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Suivi candidatures//FR", "CALSCALE:GREGORIAN"]
    for d, titre, desc in sorted(ev):
        L += ["BEGIN:VEVENT", f"UID:{uuid.uuid4()}@suivi-candidatures", f"DTSTAMP:{now}", f"DTSTART;VALUE=DATE:{d:%Y%m%d}",
              f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}", f"SUMMARY:{esc(titre)}", f"DESCRIPTION:{esc(desc)}",
              "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{esc(titre)}", "TRIGGER:PT9H", "END:VALARM", "END:VEVENT"]
    L.append("END:VCALENDAR")
    sortie = a.sortie or os.path.splitext(a.csv)[0] + "-rappels.ics"
    with open(sortie, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(L) + "\r\n")
    print(f"{len(ev)} rappel(s) dans {sortie} : importe ce fichier dans Google Agenda, Outlook ou Calendrier.")
    return 0


def main(argv: list[str]) -> int:
    cmds = {"point", "ajouter", "maj", "bilan", "html", "ics"}
    if len(argv) > 1 and argv[1] not in cmds and not argv[1].startswith("-"):
        argv = [argv[0], "point"] + argv[1:]  # compatibilité v1 : suivi.py fichier.csv
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)

    def base(nom_, aide):
        s = sp.add_parser(nom_, help=aide)
        s.add_argument("csv")
        s.add_argument("--date", type=date.fromisoformat, default=date.today(), help="date du jour / de l'action (AAAA-MM-JJ)")
        s.add_argument("--delai", type=int, default=10, help="jours ouvrés avant relance (défaut 10)")
        return s
    base("point", "point du jour")
    s = base("ajouter", "ajouter une candidature")
    s.add_argument("--entreprise", required=True)
    s.add_argument("--poste", required=True)
    s.add_argument("--canal", default="")
    s.add_argument("--statut", default="envoyee")
    s.add_argument("--lien")
    s.add_argument("--contact")
    s.add_argument("--prochaine", type=date.fromisoformat)
    s.add_argument("--notes")
    s = base("maj", "mettre à jour une candidature")
    s.add_argument("--ligne", type=int)
    s.add_argument("--entreprise")
    s.add_argument("--poste")
    s.add_argument("--statut")
    s.add_argument("--prochaine", type=lambda v: date.fromisoformat(v) if v else "")
    s.add_argument("--notes")
    s = base("bilan", "bilan mensuel")
    s.add_argument("--mois", default=date.today().strftime("%Y-%m"))
    s.add_argument("--md")
    s = base("html", "tableau de bord HTML")
    s.add_argument("--sortie")
    s = base("ics", "rappels d'agenda")
    s.add_argument("--sortie")
    a = p.parse_args(argv[1:])
    if a.cmd == "maj" and not (a.ligne or a.entreprise):
        p.error("maj : indique --ligne N ou --entreprise")
    return {"point": cmd_point, "ajouter": cmd_ajouter, "maj": cmd_maj, "bilan": cmd_bilan, "html": cmd_html, "ics": cmd_ics}[a.cmd](a)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):  # accents et symboles lisibles aussi sous Windows
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv))
