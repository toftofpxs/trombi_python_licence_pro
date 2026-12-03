"""Tests du modèle : sauvegarde puis rechargement d'un projet."""

import pickle

from model import Student, TrombiProject


def creer_projet():
    projet = TrombiProject("L3-Info")
    projet.students.append(Student("Émilie", "Durand", "emilie.jpg"))
    projet.students.append(Student("Eric", "Martin"))
    projet.photos.append("emilie.jpg")
    projet.crops["emilie.jpg"] = (10, 20, 300, 400)
    return projet


def test_save_load(tmp_path):
    projet = creer_projet()
    projet.save(tmp_path)

    assert (tmp_path / "L3-Info" / "projet.pkl").exists()

    recharge = TrombiProject.load("L3-Info", tmp_path)
    assert recharge == projet
    assert recharge is not projet


def test_ancien_fichier_sans_nouvel_attribut(tmp_path):
    """Un .pkl créé avant l'ajout de l'attribut 'crops' se recharge quand même."""
    projet = creer_projet()
    del projet.crops  # simule une ancienne version de la classe
    dossier = tmp_path / "L3-Info"
    dossier.mkdir()
    with open(dossier / "projet.pkl", "wb") as f:
        pickle.dump(projet, f)

    recharge = TrombiProject.load("L3-Info", tmp_path)
    assert recharge.crops == {}
    assert len(recharge.students) == 2
