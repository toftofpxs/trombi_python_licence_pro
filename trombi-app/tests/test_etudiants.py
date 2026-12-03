"""Tests de l'import Excel : normalisation, détection des colonnes, extraction."""

import pytest
from openpyxl import Workbook

from etudiants import (
    detecter_colonnes,
    extraire_etudiants,
    lettre_colonne,
    lire_excel,
    normaliser,
)
from model import Student


def creer_excel(chemin, lignes):
    classeur = Workbook()
    feuille = classeur.active
    for ligne in lignes:
        feuille.append(ligne)
    classeur.save(chemin)
    return chemin


# ----- normalisation -----

@pytest.mark.parametrize("texte, attendu", [
    ("Prénom", "prenom"),
    ("  NOM ", "nom"),
    ("Prénom(s)", "prenoms"),
    ("Nom de famille", "nomdefamille"),
    ("Élève_Ïñç", "eleveinc"),
])
def test_normaliser(texte, attendu):
    assert normaliser(texte) == attendu


# ----- détection des colonnes -----

@pytest.mark.parametrize("entetes, attendu", [
    (["NOM", "Prénom"], (1, 0)),
    (["prenom", "nom"], (0, 1)),
    (["N°", "Nom de famille", "Prénom(s)", "Email"], (2, 1)),
    (["Last name", "First name"], (1, 0)),
    (["Nom et prénom", "Nom", "Prénom"], (2, 1)),  # la colonne combinée est ignorée
])
def test_detection_ok(entetes, attendu):
    assert detecter_colonnes(entetes) == attendu


@pytest.mark.parametrize("entetes, attendu", [
    (["Étudiant", "Groupe"], (None, None)),  # rien de reconnu
    (["Nom", "Groupe"], (None, 0)),  # prénom manquant
    ([], (None, None)),  # aucune colonne
])
def test_detection_incomplete(entetes, attendu):
    assert detecter_colonnes(entetes) == attendu


def test_detection_deux_colonnes_nom():
    # Deux colonnes « Nom » : on prend la première.
    assert detecter_colonnes(["Nom", "Prénom", "Nom"]) == (1, 0)


# ----- lecture du fichier -----

def test_lire_excel_avec_titre_au_dessus(tmp_path):
    chemin = creer_excel(tmp_path / "liste.xlsx", [
        ["Liste des étudiants L3 Info"],
        [],
        ["N°", "NOM", "Prénom"],
        [1, "DURAND", "Émilie"],
        [2, "MARTIN", "Eric"],
    ])
    entetes, lignes = lire_excel(chemin)
    assert entetes == ["N°", "NOM", "Prénom"]
    assert lignes == [["1", "DURAND", "Émilie"], ["2", "MARTIN", "Eric"]]


def test_lire_excel_colonnes_inconnues(tmp_path):
    # Pas d'en-tête reconnu : on renvoie la première ligne non vide comme en-têtes.
    chemin = creer_excel(tmp_path / "liste.xlsx", [
        ["Étudiant", "Groupe"],
        ["Durand", "TD1"],
    ])
    entetes, lignes = lire_excel(chemin)
    assert entetes == ["Étudiant", "Groupe"]
    assert lignes == [["Durand", "TD1"]]


# ----- extraction des étudiants -----

def test_extraire_vides_et_doublons():
    lignes = [
        ["DURAND", "Émilie"],
        ["", ""],  # ligne vide
        ["Durand", "emilie"],  # doublon (casse et accents différents)
        ["MARTIN", ""],  # prénom vide : gardé
    ]
    etudiants, nb_vides, doublons = extraire_etudiants(lignes, i_prenom=1, i_nom=0)
    assert etudiants == [Student("Émilie", "DURAND"), Student("", "MARTIN")]
    assert nb_vides == 1
    assert doublons == ["emilie Durand"]


def test_extraire_ajout_a_une_liste_existante():
    existants = [Student("Eric", "Martin")]
    lignes = [["Eric", "MARTIN"], ["Léa", "Petit"]]
    etudiants, _, doublons = extraire_etudiants(lignes, 0, 1, existants)
    assert etudiants == [Student("Léa", "Petit")]
    assert doublons == ["Eric MARTIN"]


@pytest.mark.parametrize("indice, lettres", [(0, "A"), (25, "Z"), (26, "AA"), (27, "AB")])
def test_lettre_colonne(indice, lettres):
    assert lettre_colonne(indice) == lettres
