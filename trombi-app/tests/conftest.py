import os

import pytest

# Les tests d'interface tournent sans afficher de fenêtre.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="session")
def app():
    """Une seule QApplication pour tous les tests, gardée en vie jusqu'au bout.

    Si on écrit seulement `QApplication.instance() or QApplication([])` sans garder
    le résultat, Python détruit l'application aussitôt et Qt plante à la création
    du premier widget.
    """
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])
