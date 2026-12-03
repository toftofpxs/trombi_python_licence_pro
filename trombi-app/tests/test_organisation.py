"""Tests de l'association photos <-> étudiants et du glisser-déposer."""

import pytest
from PyQt6.QtCore import QMimeData, QByteArray, QPointF, Qt
from PyQt6.QtGui import QDropEvent

from model import Student, TrombiProject
from organisation import (
    associer_par_ordre_alphabetique,
    cle_tri,
    completer,
    echanger,
    etudiants_tries,
    photos_libres,
)


def projet_avec(etudiants, photos):
    projet = TrombiProject("test")
    projet.students = [Student(p, n) for p, n in etudiants]
    projet.photos = list(photos)
    return projet


def noms(etudiants):
    return [f"{e.prenom} {e.nom}" for e in etudiants]


# ----- tri -----

def test_tri_accents_et_majuscules():
    # sorted() « brut » range 'Émilie' après 'eric' (É = 201 > e = 101).
    assert sorted(["Eric", "Émilie", "emma"]) == ["Eric", "emma", "Émilie"]
    assert sorted(["Eric", "Émilie", "emma"], key=cle_tri) == ["Émilie", "emma", "Eric"]


def test_tri_par_nom_puis_prenom():
    projet = projet_avec([("Zoé", "Martin"), ("Léa", "durand"), ("Anna", "MARTIN"),
                          ("Éric", "Édouard")], [])
    assert noms(etudiants_tries(projet)) == ["Léa durand", "Éric Édouard",
                                             "Anna MARTIN", "Zoé Martin"]


# ----- association par défaut -----

def test_association_alphabetique():
    projet = projet_avec([("Léa", "Petit"), ("Emma", "Durand")], ["b.jpg", "a.jpg"])
    associer_par_ordre_alphabetique(projet)
    # Durand (1re) <- a.jpg (1re), Petit <- b.jpg
    assert {e.nom: e.photo for e in projet.students} == {"Durand": "a.jpg", "Petit": "b.jpg"}


def test_moins_de_photos_que_d_etudiants():
    projet = projet_avec([("A", "Alpha"), ("B", "Bravo"), ("C", "Charlie")], ["x.jpg"])
    completer(projet)
    assert [e.photo for e in etudiants_tries(projet)] == ["x.jpg", None, None]


def test_plus_de_photos_que_d_etudiants():
    projet = projet_avec([("A", "Alpha")], ["x.jpg", "y.jpg", "z.jpg"])
    completer(projet)
    assert projet.students[0].photo == "x.jpg"
    assert photos_libres(projet) == ["y.jpg", "z.jpg"]


def test_completer_garde_les_choix_existants():
    projet = projet_avec([("A", "Alpha"), ("B", "Bravo")], ["x.jpg", "y.jpg"])
    projet.students[0].photo = "y.jpg"  # choix fait à la main
    completer(projet)
    assert [e.photo for e in projet.students] == ["y.jpg", "x.jpg"]


# ----- suppressions (Q6.1) -----

def test_suppression_photo():
    projet = projet_avec([("A", "Alpha"), ("B", "Bravo")], ["x.jpg", "y.jpg", "z.jpg"])
    completer(projet)  # Alpha <- x, Bravo <- y, z libre
    projet.retirer_photo("x.jpg")
    assert projet.students[0].photo is None
    completer(projet)  # la photo libre z va à Alpha
    assert projet.students[0].photo == "z.jpg"


def test_suppression_etudiant_libere_sa_photo():
    projet = projet_avec([("A", "Alpha"), ("B", "Bravo")], ["x.jpg", "y.jpg"])
    completer(projet)
    del projet.students[0]
    assert photos_libres(projet) == ["x.jpg"]


def test_photo_disparue_ou_en_double():
    projet = projet_avec([("A", "Alpha"), ("B", "Bravo"), ("C", "Charlie")], ["x.jpg"])
    projet.students[0].photo = "x.jpg"
    projet.students[1].photo = "x.jpg"  # en double
    projet.students[2].photo = "fantome.jpg"  # n'existe plus
    completer(projet)
    assert [e.photo for e in projet.students] == ["x.jpg", None, None]


# ----- échange -----

def test_echange():
    a, b = Student("A", "Alpha", "x.jpg"), Student("B", "Bravo", None)
    echanger(a, b)
    assert (a.photo, b.photo) == (None, "x.jpg")


# ----- glisser-déposer dans l'onglet -----

@pytest.fixture
def onglet(app):
    from onglet_organisation import OngletOrganisation
    projet = projet_avec([("Léa", "Petit"), ("Emma", "Durand"), ("Hugo", "Bernard")],
                         ["a.jpg", "b.jpg", "c.jpg", "d.jpg"])
    projet.save = lambda *args: None  # pas d'écriture disque dans ce test
    return OngletOrganisation(projet)


def deposer(case_source, case_cible):
    """Simule le lâcher de `case_source` sur `case_cible` (sans souris réelle)."""
    from onglet_organisation import MIME_CASE
    donnees = QMimeData()
    donnees.setData(MIME_CASE, QByteArray(case_source.ident.encode()))
    evenement = QDropEvent(QPointF(10, 10), Qt.DropAction.MoveAction, donnees,
                           Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    case_cible.dropEvent(evenement)


def cases(grille):
    return [grille.itemAt(i).widget() for i in range(grille.count())]


def test_affichage(onglet):
    textes = [c.texte.text() for c in cases(onglet.grille)]
    assert textes == ["Hugo BERNARD", "Emma DURAND", "Léa PETIT"]
    assert [c.ident for c in cases(onglet.grille_libres)] == ["p:d.jpg"]


def test_deposer_echange_deux_etudiants(onglet):
    bernard, durand, _ = cases(onglet.grille)
    deposer(bernard, durand)
    photos = {e.nom: e.photo for e in onglet.projet.students}
    assert photos["Bernard"] == "b.jpg" and photos["Durand"] == "a.jpg"


def test_deposer_photo_libre_sur_etudiant(onglet):
    bernard = cases(onglet.grille)[0]
    libre = cases(onglet.grille_libres)[0]
    deposer(libre, bernard)
    assert {e.nom: e.photo for e in onglet.projet.students}["Bernard"] == "d.jpg"
    assert photos_libres(onglet.projet) == ["a.jpg"]  # l'ancienne photo est libérée
