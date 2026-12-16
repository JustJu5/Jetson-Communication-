import json
import math
import os
import re
import unicodedata
from datetime import datetime

import config

# ------------------------------------------------------------------ fichiers connus
INFOS = {
    "comptage": ("Comptage des entrées et sorties",
                 "Passages à travers la ligne virtuelle : permet de connaître l'effectif présent dans la zone."),
    "presence": ("Durée de présence",
                 "Temps passé par chaque opérateur dans le champ de la caméra."),
    "postures": ("Postures",
                 "Posture estimée (debout, assis, couché). Une posture couchée qui dure peut signaler un malaise."),
    "immobilite": ("Immobilité",
                   "Personnes restées immobiles longtemps : signal possible d'une personne à terre."),
    "vitesse": ("Vitesse de déplacement",
                "Vitesse des opérateurs : repère les déplacements brusques ou la course."),
    "trajectoires": ("Trajectoires",
                     "Chemins suivis par chaque opérateur dans la zone."),
    "regroupements": ("Regroupements",
                      "Personnes rassemblées au même endroit au même moment."),
    "heatmap": ("Carte de fréquentation",
                "Zones les plus fréquentées de l'image (carte de chaleur)."),
    "prediction": ("Prédiction",
                   "Prévision calculée par Jetson 2 à partir des données observées."),
    "tracking": ("Suivi image par image",
                 "Résultat brut du suivi ByteTrack : détections, identifiants et positions à chaque image."),
}
ORDRE = list(INFOS)
LEGENDES_IMAGES = {
    "heatmap": "Carte de fréquentation",
    "trajectoires": "Trajectoires des opérateurs",
    "regroupements": "Regroupements détectés",
    "prediction": "Prédiction",
}
EXT_IMAGES = (".png", ".jpg", ".jpeg", ".webp")
EXT_VIDEOS = (".mp4", ".webm", ".ogg")

# ------------------------------------------------------------------ outils
def norm(texte):
    """« Durée_Présence (s) » -> ['duree', 'presence', 's']"""
    t = unicodedata.normalize("NFKD", str(texte)).encode("ascii", "ignore").decode().lower()
    return [m for m in re.split(r"[^a-z0-9]+", t) if m]


def est_nombre(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def est_scalaire(v):
    return v is None or isinstance(v, (str, int, float, bool))


def propre(v):
    """Rend la valeur sûre pour le JSON du navigateur (NaN et infini -> null)."""
    if isinstance(v, float) and not math.isfinite(v):
        return None
    if isinstance(v, dict):
        return {str(k): propre(x) for k, x in v.items()}
    if isinstance(v, list):
        return [propre(x) for x in v]
    return v


def aplatir(d, prefixe="", profondeur=0):
    """{"pos": {"x": 1, "y": 2}, "ids": [3, 4]} -> {"pos.x": 1, "pos.y": 2, "ids": "3, 4"}"""
    out = {}
    for k, v in d.items():
        cle = "%s%s" % (prefixe, k)
        if isinstance(v, dict) and profondeur < 1:
            out.update(aplatir(v, cle + ".", profondeur + 1))
        elif isinstance(v, list):
            if len(v) <= 4 and all(est_scalaire(x) for x in v):
                out[cle] = ", ".join("" if x is None else (str(round(x, 2)) if isinstance(x, float) else str(x)) for x in v)
            elif v and all(isinstance(x, dict) for x in v):
                out[cle] = resume_objets(v)
            else:
                out[cle] = "%d élément%s" % (len(v), "s" if len(v) > 1 else "")
        elif isinstance(v, dict):
            out[cle] = "%d champs" % len(v)
        else:
            out[cle] = v
    return out


def resume_objets(v):
    """[{"id": 1, ...}, {"id": 3, ...}] -> "ID 1, 3" ; [{"groupe": 1, "nombre_personnes": 2}] -> "1 groupe · 2 pers." """
    cle_id = next((k for k in v[0] if norm(k) in (["id"], ["track", "id"], ["operateur"], ["id", "operateur"])), None)
    if cle_id and all(est_scalaire(x.get(cle_id)) for x in v):
        return "ID " + ", ".join(str(x.get(cle_id)) for x in v)
    cle_nb = next((k for k in v[0] if est_nombre(v[0].get(k)) and set(norm(k)) & {"personnes", "membres", "taille"}), None)
    if cle_nb:
        tailles = [x.get(cle_nb) for x in v if est_nombre(x.get(cle_nb))]
        return "%d groupe%s · %s pers." % (len(v), "s" if len(v) > 1 else "", " + ".join(str(int(t)) for t in tailles))
    return "%d élément%s" % (len(v), "s" if len(v) > 1 else "")


def liste_vers_lignes(lst):
    if all(isinstance(x, dict) for x in lst):
        return [aplatir(x) for x in lst]
    if all(est_scalaire(x) for x in lst):
        return [{"index": i, "valeur": x} for i, x in enumerate(lst)]
    if all(isinstance(x, list) for x in lst):
        return [{"col%d" % (j + 1): (y if est_scalaire(y) else json.dumps(y, ensure_ascii=False)[:80])
                 for j, y in enumerate(x)} for x in lst]
    return [{"valeur": json.dumps(x, ensure_ascii=False)[:120]} for x in lst]


# ------------------------------------------------------------------ lecture d'un fichier
def charger(chemin):
    with open(chemin, encoding="utf-8-sig") as f:
        texte = f.read()
    try:
        return json.loads(texte), "JSON"
    except ValueError as erreur_json:
        lignes = [l for l in texte.splitlines() if l.strip()]
        try:
            return [json.loads(l) for l in lignes], "JSON Lines"
        except ValueError:
            raise ValueError("JSON invalide (%s)" % erreur_json)


def structurer(data):
    """Sépare métriques simples, tableaux et répartitions."""
    metriques, tables, repartitions = [], [], []
    if isinstance(data, list):
        tables.append(("", liste_vers_lignes(data)))
    elif isinstance(data, dict):
        valeurs = list(data.values())
        if len(valeurs) >= 2 and all(isinstance(v, dict) for v in valeurs):
            # {"1": {...}, "2": {...}} : un enregistrement par clé (souvent un identifiant)
            tables.append(("", [{"id": k, **aplatir(v)} for k, v in data.items()]))
        elif len(valeurs) >= 2 and all(isinstance(v, list) for v in valeurs):
            # {"1": [points...], "2": [points...]} : un résumé par clé (ex. trajectoires par opérateur)
            lignes = []
            for k, v in data.items():
                l = {"id": k, "nombre de points": len(v)}
                if v and isinstance(v[0], (list, dict)):
                    l["début"] = aplatir({"p": v[0]})["p"] if isinstance(v[0], list) else json.dumps(v[0], ensure_ascii=False)[:60]
                    l["fin"] = aplatir({"p": v[-1]})["p"] if isinstance(v[-1], list) else json.dumps(v[-1], ensure_ascii=False)[:60]
                elif v and all(est_nombre(x) for x in v):
                    l["moyenne"] = sum(v) / len(v)
                    l["max"] = max(v)
                lignes.append(l)
            tables.append(("", lignes))
        else:
            for k, v in data.items():
                if est_scalaire(v):
                    metriques.append((str(k), v))
                elif isinstance(v, dict):
                    sous = list(v.values())
                    if sous and all(est_scalaire(x) for x in sous):
                        for kk, x in v.items():
                            metriques.append(("%s · %s" % (k, kk), x))
                        if (2 <= len(sous) <= 15 and all(est_nombre(x) for x in sous)
                                and not all(est_coord(kk) for kk in v)):      # pas un jeu de coordonnées
                            repartitions.append((str(k), v))
                    elif sous and all(isinstance(x, dict) for x in sous):
                        tables.append((str(k), [{"id": kk, **aplatir(x)} for kk, x in v.items()]))
                    else:
                        metriques.append((str(k), "%d champs" % len(v)))
                elif isinstance(v, list):
                    if v and all(est_scalaire(x) for x in v) and (len(v) <= 6 or not all(est_nombre(x) for x in v)):
                        metriques.append((str(k), ", ".join(str(x) for x in v[:12]) + (" …" if len(v) > 12 else "")))
                    elif v:
                        tables.append((str(k), liste_vers_lignes(v)))
                    else:
                        metriques.append((str(k), "vide"))
            # un dictionnaire de nombres sans mot de résumé = une répartition (ex. postures)
            nombres = [(k, v) for k, v in data.items() if est_nombre(v)]
            if 2 <= len(nombres) == len(data) <= 15 and not any(
                    set(norm(k)) & {"total", "nb", "nombre", "moyenne", "max", "min", "fps", "duree"} for k, _ in nombres):
                repartitions.append(("", dict(nombres)))
    else:
        metriques.append(("valeur", data))
    tables.sort(key=lambda t: -len(t[1]))
    return metriques, tables, repartitions


# ------------------------------------------------------------------ colonnes et graphiques
MOTS_AXE = {"frame", "frames", "image", "temps", "time", "timestamp", "heure", "seconde", "secondes",
            "instant", "t", "ts", "date"}
MOTS_PAS_AXE = {"nb", "nombre", "total", "count"}
MOTS_ID = {"id", "operateur", "personne", "track", "person", "ids"}
MOTS_COORD = {"x", "y", "cx", "cy", "x1", "y1", "x2", "y2", "bbox", "w", "h", "largeur", "hauteur", "lat", "lon"}
MOTS_PREFERES = ("duree", "vitesse", "speed", "distance", "nb", "nombre", "count", "personnes",
                 "detectees", "suivies", "densite", "valeur", "score", "probabilite")
MOTS_CATEGORIE = {"posture", "type", "etat", "statut", "zone", "classe", "categorie", "label", "direction", "sens", "evenement"}


def colonnes(lignes, max_col=14):
    cols = []
    for l in lignes[:200]:
        for k in l:
            if k not in cols:
                cols.append(k)
    return cols[:max_col], len(cols) > max_col


def numerique(lignes, col):
    vals = [l.get(col) for l in lignes if l.get(col) is not None]
    return bool(vals) and sum(est_nombre(v) for v in vals) >= 0.8 * len(vals)


def est_axe(col):
    m = set(norm(col))
    return bool(m & MOTS_AXE) and not (m & MOTS_PAS_AXE)


def est_id(col):
    """Identifiant de personne (« id », « track_id »…), mais pas « frame_id » qui numérote les images."""
    return bool(set(norm(col)) & MOTS_ID) and not est_axe(col)


def est_coord(col):
    return bool(set(norm(col)) & MOTS_COORD)


def score_pref(col):
    t = " ".join(norm(col))
    for i, mot in enumerate(MOTS_PREFERES):
        if mot in t:
            return i
    return len(MOTS_PREFERES)


def reduire(xs, ys_listes, n=600):
    pas = max(1, len(xs) // n)
    return xs[::pas], [ys[::pas] for ys in ys_listes]


def graphique(lignes, repartitions):
    """Graphique tiré du tableau principal ; à défaut, d'une répartition (ex. {"debout": 80, "assis": 15})."""
    g = graphique_lignes(lignes) if len(lignes) >= 2 else None
    if g is None and repartitions:
        nom, d = repartitions[0]
        g = {"type": "bar", "titre": "Répartition" + (" · " + nom if nom else ""),
             "labels": [str(k) for k in d], "series": [{"nom": nom or "valeur", "data": list(d.values())}]}
    return g


def graphique_lignes(lignes):
    cols, _ = colonnes(lignes, 40)
    nums = [c for c in cols if numerique(lignes, c)]
    axe = next((c for c in cols if est_axe(c)), None)
    ys = sorted([c for c in nums if c != axe and not est_id(c) and not est_coord(c) and c != "index"], key=score_pref)

    if "index" in cols and "valeur" in nums and len(cols) == 2:          # simple liste de nombres
        xs, (vs,) = reduire([l["index"] for l in lignes], [[l["valeur"] for l in lignes]])
        return {"type": "line", "titre": "Valeurs", "axe": "index", "labels": xs, "series": [{"nom": "valeur", "data": vs}]}

    if axe and ys:
        series = ys[:3]
        groupes = {}
        for l in lignes:                    # plusieurs lignes par instant : moyenne
            x = l.get(axe)
            if x is None:
                continue
            g = groupes.setdefault(x, [[] for _ in series])
            for i, c in enumerate(series):
                if est_nombre(l.get(c)):
                    g[i].append(l[c])
        try:
            xs = sorted(groupes)
        except TypeError:
            xs = list(groupes)
        data = [[(sum(groupes[x][i]) / len(groupes[x][i])) if groupes[x][i] else None for x in xs] for i in range(len(series))]
        xs, data = reduire(xs, data)
        moyenne = len(groupes) < len(lignes)
        return {"type": "line", "titre": "Évolution selon « %s »" % axe + (" (moyenne par instant)" if moyenne else ""), "axe": axe,
                "labels": xs, "series": [{"nom": c, "data": d} for c, d in zip(series, data)]}

    col_id = next((c for c in cols if est_id(c)), None)
    if col_id and ys:
        y = ys[0]
        paires = [(l.get(col_id), l.get(y)) for l in lignes if est_nombre(l.get(y))]
        paires.sort(key=lambda p: -p[1])
        paires = paires[:25]
        return {"type": "bar", "titre": "%s par %s" % (y, col_id) + (" (25 plus grandes)" if len(lignes) > 25 else ""),
                "labels": [str(p[0]) for p in paires], "series": [{"nom": y, "data": [p[1] for p in paires]}]}

    for c in sorted(cols, key=lambda c: 0 if set(norm(c)) & MOTS_CATEGORIE else 1):
        vals = [l.get(c) for l in lignes if isinstance(l.get(c), str)]
        distincts = sorted(set(vals))
        if (vals and 2 <= len(distincts) <= 12 and len(vals) >= 0.8 * len(lignes)
                and len(vals) >= 2 * len(distincts)):          # des catégories qui se répètent vraiment
            return {"type": "bar", "titre": "Nombre par %s" % c, "labels": distincts,
                    "series": [{"nom": "nombre", "data": [vals.count(v) for v in distincts]}]}
    return None


# ------------------------------------------------------------------ indicateurs du haut de page
def chercher(metriques, motifs):
    """Première métrique numérique dont le nom contient tous les mots d'un motif."""
    for motif in motifs:
        for cle, v in metriques:
            if est_nombre(v) and all(m in norm(cle) for m in motif):
                return v, cle
    return None, None


def col_avec(lignes, mots):
    cols, _ = colonnes(lignes, 60)
    for c in cols:
        if set(norm(c)) & set(mots) and numerique(lignes, c):
            return c
    return None


def unite_duree(cle):
    m = set(norm(cle))
    if m & {"min", "minutes", "minute"}:
        return 60
    if m & {"ms", "millisecondes"}:
        return 0.001
    return 1


def indicateur(label, valeur=None, source=None, unite="", detail="", format_="nombre"):
    return {"label": label, "valeur": propre(valeur), "source": source, "unite": unite,
            "detail": detail, "format": format_}


def indicateurs(fichiers):
    f = {x["cle"]: x for x in fichiers if x["etat"] == "ok"}
    m = lambda k: f[k]["_metriques"] if k in f else []
    t = lambda k: f[k]["_lignes"] if k in f else []
    out = []

    # 1. images analysées
    v, c = chercher(m("tracking"), [["total", "image"], ["total", "frame"], ["nombre", "image"], ["nb", "image"],
                                     ["nb", "frame"], ["frames"], ["images"]])
    if v is not None:
        out.append(indicateur("Images analysées", v, "resultats_tracking.json · %s" % c))
    elif t("tracking"):
        axe = next((col for col in colonnes(t("tracking"), 60)[0] if est_axe(col)), None)
        n = len({l.get(axe) for l in t("tracking")}) if axe else len(t("tracking"))
        out.append(indicateur("Images analysées", n, "resultats_tracking.json · %s" % (
            "valeurs distinctes de « %s »" % axe if axe else "nombre de lignes")))
    else:
        out.append(indicateur("Images analysées", source="resultats_tracking.json"))

    # 2. opérateurs suivis
    n, src = None, None
    for cle in ("presence", "tracking", "trajectoires"):
        lignes = t(cle)
        col_id = next((c for c in colonnes(lignes, 60)[0] if est_id(c)), None) if lignes else None
        if col_id:
            n = len({str(l.get(col_id)) for l in lignes if l.get(col_id) is not None})
            src = "resultats_%s.json · identifiants distincts « %s »" % (cle, col_id)
            break
    if n is None:
        n, c = chercher(m("presence") + m("tracking"), [["operateur"], ["personnes"], ["ids"]])
        src = c and "champ « %s »" % c
    out.append(indicateur("Opérateurs suivis", n, src or "resultats_presence.json"))

    # 3. entrées / sorties
    e, ce = chercher(m("comptage"), [["entree"], ["entrees"], ["in"]])
    s, cs = chercher(m("comptage"), [["sortie"], ["sorties"], ["out"]])
    if e is None and t("comptage"):
        textes = [" ".join(norm(" ".join(str(x) for x in l.values()))) for l in t("comptage")]
        e = sum("entree" in x for x in textes) or None
        s = sum("sortie" in x for x in textes) or (0 if e else None)
        ce = cs = "lignes contenant « entrée » / « sortie »"
    if e is not None or s is not None:
        present = (e or 0) - (s or 0)
        out.append(indicateur("Entrées / sorties", "%s / %s" % (_txt(e), _txt(s)),
                              "resultats_comptage.json · %s" % (ce or cs), format_="texte",
                              detail="présents à la fin : %d" % max(0, present)))
    else:
        out.append(indicateur("Entrées / sorties", source="resultats_comptage.json"))

    # 4. présence moyenne
    lignes = t("presence")
    col = col_avec(lignes, ["duree", "duration", "temps", "presence"]) if lignes else None
    if col:
        vals = [l[col] * unite_duree(col) for l in lignes if est_nombre(l.get(col))]
        out.append(indicateur("Présence moyenne", sum(vals) / len(vals), "resultats_presence.json · « %s »" % col,
                              format_="duree", detail="maximum : %s" % _duree(max(vals))))
    else:
        v, c = chercher(m("presence"), [["duree", "moyenne"], ["moyenne"], ["duree"]])
        out.append(indicateur("Présence moyenne", v and v * unite_duree(c), c and "resultats_presence.json · %s" % c
                              or "resultats_presence.json", format_="duree"))

    # 5. immobilités
    if t("immobilite"):
        out.append(indicateur("Immobilités détectées", len(t("immobilite")), "resultats_immobilite.json · lignes",
                              detail="enregistrements dans le fichier"))
    else:
        v, c = chercher(m("immobilite"), [["nb"], ["nombre"], ["total"], ["count"]])
        out.append(indicateur("Immobilités détectées", v, c and "resultats_immobilite.json · %s" % c
                              or "resultats_immobilite.json"))

    # 6. vitesse moyenne
    v, c = chercher(m("vitesse"), [["vitesse", "moyenne"], ["moyenne"], ["moy"], ["mean"], ["vitesse"]])
    if v is None and t("vitesse"):
        c = col_avec(t("vitesse"), ["vitesse", "speed", "v"]) or col_avec(t("vitesse"), ["valeur", "moyenne"])
        if c:
            vals = [l[c] for l in t("vitesse") if est_nombre(l.get(c))]
            v = sum(vals) / len(vals)
    unite = "px/s" if c and "px" in norm(c) else ("m/s" if c and set(norm(c)) & {"m", "ms", "mps"} else "")
    out.append(indicateur("Vitesse moyenne", v, c and "resultats_vitesse.json · « %s »" % c
                          or "resultats_vitesse.json", unite=unite))

    # 7. regroupements : d'abord un total écrit dans le fichier, sinon le maximum simultané, sinon les lignes
    v, c = chercher(m("regroupements"), [["total", "groupes"], ["nb", "groupes"], ["nombre", "groupes"], ["total"]])
    if v is not None:
        out.append(indicateur("Regroupements", v, "resultats_regroupements.json · %s" % c))
    elif t("regroupements"):
        col = col_avec(t("regroupements"), ["groupe", "groupes", "regroupement", "regroupements"])
        if col:
            vals = [l[col] for l in t("regroupements") if est_nombre(l.get(col))]
            out.append(indicateur("Regroupements", max(vals), "resultats_regroupements.json · « %s »" % col,
                                  detail="maximum simultané · %d instants avec groupe" % sum(1 for x in vals if x > 0)))
        else:
            out.append(indicateur("Regroupements", len(t("regroupements")), "resultats_regroupements.json · lignes",
                                  detail="enregistrements dans le fichier"))
    else:
        out.append(indicateur("Regroupements", source="resultats_regroupements.json"))

    # 8. postures : part des observations « couché / allongé »
    part, source, detail = None, "resultats_postures.json", "part des observations"
    lignes_post, col_post = [], None
    for nom, lignes in (f.get("postures", {}).get("_tables") or []):
        cols, _ = colonnes(lignes, 60)
        c = next((c for c in cols if norm(c) == ["posture"]), None)
        if c:
            lignes_post, col_post = lignes, c
            break
    vals = [" ".join(norm(l[col_post])) for l in lignes_post if isinstance(l.get(col_post), str)]
    if vals:
        couche = sum(1 for x in vals if re.search(r"couch|allong|sol|chute", x))
        part = 100 * couche / len(vals)
        autres = {}
        for x in vals:
            autres[x] = autres.get(x, 0) + 1
        detail = "%d observations · " % len(vals) + " · ".join(
            "%s %d %%" % (k, round(100 * n / len(vals))) for k, n in sorted(autres.items(), key=lambda p: -p[1])[:3])
        source = "resultats_postures.json · « %s »" % col_post
    else:
        g = f.get("postures", {}).get("graphique")
        if g and g.get("type") == "bar":
            labels = [" ".join(norm(x)) for x in g["labels"]]
            data = g["series"][0]["data"]
            total = sum(x for x in data if est_nombre(x))
            idx = [i for i, l in enumerate(labels) if re.search(r"couch|allong|sol|chute", l)]
            if total and idx:
                part = 100 * sum(data[i] for i in idx) / total
                source = "resultats_postures.json · répartition"
    out.append(indicateur("Posture couchée", part, source, unite="%", detail=detail))
    return out


def _txt(v):
    return "—" if v is None else str(int(v)) if est_nombre(v) and float(v).is_integer() else str(v)


def _duree(s):
    s = int(round(s))
    return "%d min %02d s" % (s // 60, s % 60) if s >= 60 else "%d s" % s


# ------------------------------------------------------------------ rapport complet
_cache = {}


def lire_fichier(chemin):
    st = os.stat(chemin)
    cle_cache = (chemin, st.st_mtime, st.st_size)
    if cle_cache in _cache:
        return _cache[cle_cache]
    nom = os.path.basename(chemin)
    base = os.path.splitext(nom)[0]
    cle = base[len("resultats_"):] if base.startswith("resultats_") else base
    titre, description = INFOS.get(cle, (base.replace("_", " ").capitalize(), ""))
    res = {"nom": nom, "cle": cle, "titre": titre, "description": description,
           "taille": st.st_size, "modifie": st.st_mtime}
    try:
        data, fmt = charger(chemin)
        metriques, tables, repartitions = structurer(data)
        lignes = tables[0][1] if tables else []
        res.update(etat="ok", format=fmt, _metriques=metriques, _lignes=lignes, _tables=tables,
                   metriques=[{"cle": k, "valeur": propre(v)} for k, v in metriques[:30]],
                   metriques_cachees=max(0, len(metriques) - 30),
                   graphique=propre(graphique(lignes, repartitions)),
                   tables=[])
        for nom_table, lt in tables[:3]:
            cols, trop = colonnes(lt)
            res["tables"].append({"nom": nom_table, "colonnes": cols, "colonnes_cachees": trop,
                                  "total": len(lt),
                                  "lignes": propre([[l.get(c) for c in cols] for l in lt[:config.LIGNES_MAX]])})
    except Exception as e:      # un fichier abîmé ne doit jamais casser la page
        res.update(etat="erreur", erreur=str(e)[:200])
    _cache.clear() if len(_cache) > 200 else None
    _cache[cle_cache] = res
    return res


def rapport():
    dossier = config.DOSSIER_RESULTATS
    if not os.path.isdir(dossier):
        return {"dossier": dossier, "existe": False, "fichiers": [], "images": [], "videos": [],
                "indicateurs": [], "signature": "absent"}
    noms = sorted(os.listdir(dossier))
    jsons = [n for n in noms if n.lower().endswith(".json")]
    fichiers = [lire_fichier(os.path.join(dossier, n)) for n in jsons]
    fichiers.sort(key=lambda x: (ORDRE.index(x["cle"]) if x["cle"] in ORDRE else len(ORDRE), x["nom"]))
    images, videos = [], []
    for n in noms:
        chemin = os.path.join(dossier, n)
        base, ext = os.path.splitext(n)
        if ext.lower() in EXT_IMAGES:
            images.append({"nom": n, "legende": LEGENDES_IMAGES.get(base, base.replace("_", " ").capitalize()),
                           "modifie": os.path.getmtime(chemin)})
        elif ext.lower() in EXT_VIDEOS:
            videos.append({"nom": n, "taille": os.path.getsize(chemin), "modifie": os.path.getmtime(chemin)})
    for f in fichiers:                       # image associée : resultats_heatmap.json <-> heatmap.png
        f["image"] = next((i["nom"] for i in images if os.path.splitext(i["nom"])[0] == f["cle"]), None)
    tous = fichiers + images + videos
    dernier = max((x["modifie"] for x in tous), default=None)
    return {
        "dossier": dossier, "existe": True,
        "dernier": dernier,
        "dernier_txt": datetime.fromtimestamp(dernier).strftime("%d/%m/%Y à %H:%M:%S") if dernier else None,
        "signature": signature(),
        "indicateurs": indicateurs(fichiers),
        "fichiers": [{k: v for k, v in f.items() if not k.startswith("_")} for f in fichiers],
        "images": images, "videos": videos,
    }


def signature():
    """Change dès qu'un fichier du dossier est ajouté, modifié ou supprimé."""
    dossier = config.DOSSIER_RESULTATS
    if not os.path.isdir(dossier):
        return "absent"
    parts = []
    for n in sorted(os.listdir(dossier)):
        try:
            st = os.stat(os.path.join(dossier, n))
            parts.append("%s:%d:%d" % (n, st.st_mtime_ns, st.st_size))
        except OSError:
            pass
    return str(hash("|".join(parts)))
