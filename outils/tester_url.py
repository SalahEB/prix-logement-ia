"""
Teste une API déployée (locale ou Cloud) avec plusieurs logements, valides et invalides.
N'utilise que la bibliothèque standard de Python : aucune installation nécessaire.

Utilisation :
    python outils/tester_url.py http://127.0.0.1:8000
    python outils/tester_url.py https://<votre-url-cloud>
"""
import json
import os
import sys
import urllib.error
import urllib.request

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8000"
TYPE = {"surface_m2": 150, "chambres": 3, "salles_de_bain": 2, "etages": 1, "age_ans": 30,
        "distance_centre_km": 12, "bord_de_l_eau": False, "etat": 3, "qualite": 7}

CAS = [
    ("Maison type", TYPE, 200),
    ("Petit appartement ancien", {**TYPE, "surface_m2": 60, "chambres": 1, "salles_de_bain": 1,
                                  "age_ans": 80, "distance_centre_km": 3}, 200),
    ("Grande maison récente au bord de l'eau", {**TYPE, "surface_m2": 320, "chambres": 5,
                                                "salles_de_bain": 3.5, "etages": 2, "age_ans": 5,
                                                "bord_de_l_eau": True, "qualite": 10}, 200),
    ("Surface négative", {**TYPE, "surface_m2": -5}, 422),
    ("État hors bornes", {**TYPE, "etat": 9}, 422),
    ("Champ manquant", {k: v for k, v in TYPE.items() if k != "qualite"}, 422),
]


def appeler(methode, chemin, corps=None):
    donnees = json.dumps(corps).encode() if corps is not None else None
    entetes = {"Content-Type": "application/json"}
    if os.getenv("API_KEY"):
        entetes["X-API-Key"] = os.environ["API_KEY"]
    requete = urllib.request.Request(BASE + chemin, data=donnees, method=methode,
                                     headers=entetes)
    try:
        with urllib.request.urlopen(requete, timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


statut, sante = appeler("GET", "/health")
print(f"GET /health      -> {statut} {sante}")
sante_ok = statut == 200 and sante.get("modele_charge") is True
statut, info = appeler("GET", "/model-info")
print(f"GET /model-info  -> {statut} version={info.get('version')} sha256={str(info.get('sha256_fichier_charge'))[:16]}...")
info_ok = statut == 200 and info.get("integrite_ok") is True

reussis = 0
for nom, corps, attendu in CAS:
    statut, rep = appeler("POST", "/predict", corps)
    ok = statut == attendu
    reussis += ok
    detail = rep.get("detail", rep)
    if statut == 200 and "prix_estime_usd" in rep:
        detail = f"{rep['prix_estime_usd']:,.0f} USD"
    elif isinstance(detail, list):
        detail = "; ".join(str(e.get("msg", e)) for e in detail)
    print(f"[{'OK ' if ok else 'ÉCHEC'}] {nom:42s} -> {statut} (attendu {attendu}) {detail}")
print(f"\n{reussis}/{len(CAS)} cas conformes")
sys.exit(0 if reussis == len(CAS) and sante_ok and info_ok else 1)
