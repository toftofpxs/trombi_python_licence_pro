"""Vignettes des photos, partagées par les onglets « Photos » et « Organisation »."""

from functools import lru_cache
from pathlib import Path

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QPixmap

TAILLE_VIGNETTE = QSize(120, 160)


def vignette(chemin, taille=TAILLE_VIGNETTE):
    """QPixmap réduite de l'image `chemin` (vide si le fichier n'existe pas).

    Le cache est indexé par la date de modification du fichier : une photo
    recadrée (donc réécrite) a une nouvelle date, sa vignette est recalculée
    sans qu'on ait besoin de vider le cache à la main.
    """
    chemin = Path(chemin)
    try:
        date = chemin.stat().st_mtime_ns
    except OSError:
        return QPixmap()
    return _vignette(str(chemin), date, taille.width(), taille.height())


@lru_cache(maxsize=512)
def _vignette(chemin, _date, largeur, hauteur):
    pixmap = QPixmap(chemin)
    if pixmap.isNull():
        return pixmap
    return pixmap.scaled(largeur, hauteur, Qt.AspectRatioMode.KeepAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)
