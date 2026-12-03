"""Tests de la validation des noms de trombinoscope et de la liste des projets."""

import pytest

from model import TrombiProject, lister_projets, verifier_nom


@pytest.mark.parametrize("nom", ["L3-Info", "Promo 2026", "Élèves_BTS", "M1.IA"])
def test_noms_valides(nom):
    assert verifier_nom(nom) is None


@pytest.mark.parametrize(
    "nom",
    ["", "   ", "L3/Info", "a:b", "quoi?", 'x"y', "a*b", "a|b", "<a>", "a\\b",
     "CON", "nul", "COM1", "lpt9.txt", "fin.", " espace"],
)
def test_noms_invalides(nom):
    assert verifier_nom(nom) is not None


def test_lister_projets(tmp_path):
    assert lister_projets(tmp_path / "inexistant") == []

    TrombiProject("b-projet").save(tmp_path)
    TrombiProject("A-projet").save(tmp_path)
    (tmp_path / "dossier-sans-pkl").mkdir()

    assert lister_projets(tmp_path) == ["A-projet", "b-projet"]
