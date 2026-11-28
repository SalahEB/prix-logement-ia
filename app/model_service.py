"""Chargement du modèle entraîné et calcul des prédictions."""
import hashlib
import json
import logging
from pathlib import Path

import joblib
import pandas as pd

logger = logging.getLogger("api.modele")


class ServiceModele:
    """Garde en mémoire le pipeline scikit-learn et ses métadonnées."""

    def __init__(self, dossier: Path):
        self.dossier = Path(dossier)
        self.pipeline = None
        self.metadata: dict = {}
        self.sha256_charge: str | None = None

    def charger(self) -> None:
        # Un échec de chargement ne doit jamais laisser un service déclaré prêt.
        self.pipeline = None
        self.metadata = {}
        self.sha256_charge = None
        chemin_modele = self.dossier / "model.joblib"
        chemin_meta = self.dossier / "metadata.json"
        if not chemin_modele.exists():
            raise FileNotFoundError(f"Modèle introuvable : {chemin_modele}")
        # On calcule l'empreinte du fichier réellement chargé, pour pouvoir la comparer.
        empreinte = hashlib.sha256(chemin_modele.read_bytes()).hexdigest()
        metadata = json.loads(chemin_meta.read_text(encoding="utf-8"))
        if metadata.get("sha256_modele") != empreinte:
            raise ValueError("L'empreinte du modèle ne correspond pas aux métadonnées")
        if not metadata.get("version") or not metadata.get("variables"):
            raise ValueError("Métadonnées incomplètes : version et variables requises")
        pipeline = joblib.load(chemin_modele)
        self.metadata = metadata
        self.sha256_charge = empreinte
        self.pipeline = pipeline
        logger.info("Modèle %s chargé (sha256=%s...)",
                    self.metadata.get("version"), self.sha256_charge[:12])

    @property
    def pret(self) -> bool:
        return self.pipeline is not None

    def predire(self, caracteristiques: dict) -> float:
        # Le pipeline attend un tableau pandas avec les colonnes dans l'ordre de l'entraînement.
        ligne = pd.DataFrame([caracteristiques])[self.metadata["variables"]]
        ligne["bord_de_l_eau"] = ligne["bord_de_l_eau"].astype(int)
        return float(self.pipeline.predict(ligne)[0])
