"""Tests de l'export Word : calcul de la mise en page et contenu du .docx."""

import pytest
from docx import Document
from docx.oxml.ns import qn
from PIL import Image

from export_word import (
    HAUTEUR_PAGE,
    LARGEUR_PAGE,
    MARGE_PAGE,
    calculer_mise_en_page,
    exporter_word,
)
from model import Student, TrombiProject
from photos import RATIO, chemin_recadree


@pytest.mark.parametrize("nb_colonnes", range(1, 11))
def test_mise_en_page_tient_dans_la_page(nb_colonnes):
    m = calculer_mise_en_page(nb_colonnes)
    assert m.largeur_photo <= m.largeur_colonne
    assert m.largeur_colonne * nb_colonnes <= LARGEUR_PAGE - 2 * MARGE_PAGE + 1e-9
    assert m.hauteur_photo < HAUTEUR_PAGE - 2 * MARGE_PAGE
    assert m.largeur_photo / m.hauteur_photo == pytest.approx(RATIO)
    assert m.lignes_par_page >= 1


def test_mise_en_page_5_colonnes():
    m = calculer_mise_en_page(5)
    # (21 - 2 x 1,5) / 5 = 3,6 cm par colonne ; 3,6 - 2 x 0,2 = 3,2 cm de photo
    assert m.largeur_colonne == pytest.approx(3.6)
    assert m.largeur_photo == pytest.approx(3.2)
    assert m.hauteur_photo == pytest.approx(3.2 * 4 / 3)


def test_une_colonne_photo_limitee_en_hauteur():
    # Sans limite, la photo ferait 17,6 x 23,5 cm : trop haute avec le titre.
    m = calculer_mise_en_page(1)
    assert m.largeur_photo < 17.6
    assert m.lignes_par_page == 1


def test_zero_colonne():
    with pytest.raises(ValueError):
        calculer_mise_en_page(0)


@pytest.fixture
def projet(tmp_path):
    projet = TrombiProject("L3 Info")
    projet.students = [Student("Léa", "Petit", "b.jpg"), Student("Emma", "Durand", "a.jpg"),
                       Student("Hugo", "Bernard", None)]
    projet.photos = ["a.jpg", "b.jpg"]
    projet.folder = lambda *args: tmp_path  # le dossier du projet est tmp_path
    (tmp_path / "photos").mkdir()
    for nom in projet.photos:
        Image.new("RGB", (900, 1200), "gray").save(chemin_recadree(tmp_path, nom))
    return projet


def textes_cellules(tableau):
    return [cellule.text.strip() for ligne in tableau.rows for cellule in ligne.cells]


def test_export(projet, tmp_path):
    sortie = tmp_path / "trombi.docx"
    nb = exporter_word(projet, sortie, nb_colonnes=2, titre="Promo 2026")
    assert nb == 3

    document = Document(sortie)
    assert document.paragraphs[0].text == "Promo 2026"
    tableau = document.tables[0]
    assert (len(tableau.rows), len(tableau.columns)) == (2, 2)  # 3 étudiants -> 2 lignes
    # Ordre alphabétique, nom en majuscules, case manquante en fin de tableau vide.
    assert textes_cellules(tableau) == [
        "(photo manquante)\nHugo BERNARD", "Emma DURAND", "Léa PETIT", ""]
    assert len(document.inline_shapes) == 2  # 2 photos insérées
    # Chaque ligne est insécable (<w:cantSplit/>).
    for ligne in tableau.rows:
        assert ligne._tr.trPr.find(qn("w:cantSplit")) is not None


def test_export_sans_les_etudiants_sans_photo(projet, tmp_path):
    nb = exporter_word(projet, tmp_path / "t.docx", nb_colonnes=5, inclure_sans_photo=False)
    assert nb == 2


def test_export_vide(tmp_path):
    with pytest.raises(ValueError):
        exporter_word(TrombiProject("vide"), tmp_path / "t.docx")
