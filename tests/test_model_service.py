"""Un artefact incohérent ne doit pas être annoncé comme prêt."""
import hashlib
import json

import pytest

from app.model_service import ServiceModele


@pytest.mark.parametrize("erreur", ["absent", "json", "empreinte", "champs"])
def test_chargement_invalide_reste_indisponible(tmp_path, erreur):
    contenu = b"modele de test"
    (tmp_path / "model.joblib").write_bytes(contenu)
    meta = {"sha256_modele": hashlib.sha256(contenu).hexdigest()}
    if erreur == "empreinte":
        meta["sha256_modele"] = "incorrect"
    if erreur != "absent":
        (tmp_path / "metadata.json").write_text(
            "{" if erreur == "json" else json.dumps(meta), encoding="utf-8"
        )
    service = ServiceModele(tmp_path)
    service.pipeline = object()  # Simule également un rechargement après un succès.
    with pytest.raises((ValueError, FileNotFoundError)):
        service.charger()
    assert not service.pret
    assert service.metadata == {}
    assert service.sha256_charge is None
