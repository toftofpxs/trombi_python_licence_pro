"""Tests du traitement des photos (cadre, compression, EXIF, import)."""

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from photos import (
    RATIO,
    TAILLE_MAX_OCTETS,
    ajuster_cadre,
    cadre_par_defaut,
    calculer_cadre,
    charger_image,
    chemin_original,
    chemin_recadree,
    compresser,
    deplacer_cadre,
    detecter_visages,
    importer_photo,
    nom_disponible,
    redimensionner_cadre,
)

DOSSIER_IMAGES = Path(__file__).parent.parent / "images"


def dans_image(cadre, taille):
    x, y, l, h = cadre
    return x >= 0 and y >= 0 and x + l <= taille[0] and y + h <= taille[1]


def bon_ratio(cadre):
    return abs(cadre[2] / cadre[3] - RATIO) < 0.01


# ----- calcul du cadre -----

@pytest.mark.parametrize("visage, taille", [
    ((1000, 800, 400, 400), (3000, 4000)),  # visage au milieu
    ((10, 10, 400, 400), (3000, 4000)),  # visage collé en haut à gauche
    ((2590, 3590, 400, 400), (3000, 4000)),  # visage collé en bas à droite
    ((100, 100, 900, 900), (1000, 1200)),  # visage énorme : cadre plus grand que l'image
    ((500, 300, 200, 200), (4000, 1000)),  # image très large (paysage)
])
def test_cadre_dans_image_et_bon_ratio(visage, taille):
    cadre = calculer_cadre(visage, taille)
    assert dans_image(cadre, taille)
    assert bon_ratio(cadre)


def test_cadre_contient_le_visage():
    visage = (1000, 800, 400, 400)
    x, y, l, h = calculer_cadre(visage, (3000, 4000))
    fx, fy, fl, fh = visage
    assert x <= fx and fx + fl <= x + l
    assert y <= fy and fy + fh <= y + h
    # visage centré horizontalement
    assert abs((x + l / 2) - (fx + fl / 2)) <= 1


def test_ajuster_cadre_decale_sans_reduire():
    # Cadre qui dépasse à gauche de 50 px : il est décalé, pas réduit.
    assert ajuster_cadre(-50, 0, 300, 400, 1000, 1000) == (0, 0, 300, 400)


@pytest.mark.parametrize("taille", [(3000, 4000), (4000, 3000), (1000, 1000)])
def test_cadre_par_defaut(taille):
    cadre = cadre_par_defaut(taille)
    assert dans_image(cadre, taille)
    assert bon_ratio(cadre)


# ----- compression -----

def test_compression_image_difficile():
    # Du bruit aléatoire se compresse très mal : pire cas pour la boucle.
    pixels = np.random.default_rng(0).integers(0, 256, (3000, 2250, 3), dtype=np.uint8)
    octets = compresser(Image.fromarray(pixels))
    assert len(octets) <= TAILLE_MAX_OCTETS


# ----- EXIF -----

def test_exif_orientation(tmp_path):
    # Image stockée en paysage (400x300) avec Orientation=6 (« tourner de 90° »).
    image = Image.new("RGB", (400, 300), "red")
    exif = image.getexif()
    exif[0x0112] = 6
    chemin = tmp_path / "couchee.jpg"
    image.save(chemin, exif=exif)

    assert Image.open(chemin).size == (400, 300)  # pixels bruts : couchée
    assert charger_image(chemin).size == (300, 400)  # après redressement : debout


# ----- import -----

def test_nom_disponible(tmp_path):
    (tmp_path / "originaux").mkdir()
    (tmp_path / "photos").mkdir()
    assert nom_disponible(tmp_path, "a.png") == "a.png"
    (tmp_path / "photos" / "a.jpg").touch()  # a.png donnerait photos/a.jpg : déjà pris
    assert nom_disponible(tmp_path, "a.png") == "a_2.png"


def test_import_sans_visage(tmp_path):
    source = tmp_path / "mur.png"
    Image.new("RGB", (800, 600), "gray").save(source)
    projet = tmp_path / "projet"

    nom, cadre, alerte = importer_photo(source, projet)
    assert nom == "mur.png"
    assert "Aucun visage" in alerte
    assert chemin_original(projet, nom).read_bytes() == source.read_bytes()  # original intact
    assert Image.open(chemin_recadree(projet, nom)).format == "JPEG"


@pytest.mark.skipif(not DOSSIER_IMAGES.is_dir(), reason="dossier images/ absent")
def test_import_photos_reelles(tmp_path):
    for source in sorted(DOSSIER_IMAGES.glob("*.jpg")):
        nom, cadre, alerte = importer_photo(source, tmp_path)
        recadree = chemin_recadree(tmp_path, nom)
        assert recadree.stat().st_size <= TAILLE_MAX_OCTETS, nom
        assert bon_ratio(cadre)
        assert len(detecter_visages(charger_image(recadree))) >= 1, f"visage perdu : {nom}"


# ----- recadrage manuel (étape 5) -----

TAILLE = (3000, 4000)
CADRE = (1000, 1000, 900, 1200)


def test_deplacer_cadre():
    assert deplacer_cadre(CADRE, 100, -50, TAILLE) == (1100, 950, 900, 1200)
    # Bloqué par les bords, la taille ne change pas.
    assert deplacer_cadre(CADRE, -5000, 9000, TAILLE) == (0, 2800, 900, 1200)


def test_redimensionner_coin_bas_droit():
    # On tire le coin bas-droit vers la droite : l'ancre (haut-gauche) ne bouge pas.
    x, y, l, h = redimensionner_cadre(CADRE, "bd", (2200, 2200), TAILLE)
    assert (x, y) == (1000, 1000)
    assert l == 1200 and h == 1600  # la plus grande des deux demandes, au ratio 3/4


def test_redimensionner_coin_haut_gauche():
    # L'ancre est le coin bas-droit (1900, 2200).
    x, y, l, h = redimensionner_cadre(CADRE, "hg", (1300, 1300), TAILLE)
    assert (x + l, y + h) == (1900, 2200)
    assert bon_ratio((x, y, l, h))


@pytest.mark.parametrize("coin, point", [
    ("bd", (99999, 99999)), ("hg", (-99999, -99999)),
    ("hd", (99999, -99999)), ("bg", (-99999, 99999)),
])
def test_redimensionner_reste_dans_image(coin, point):
    cadre = redimensionner_cadre(CADRE, coin, point, TAILLE)
    assert dans_image(cadre, TAILLE)
    assert bon_ratio(cadre)


def test_redimensionner_taille_minimale():
    # La souris passe de l'autre côté de l'ancre : le cadre ne s'inverse pas.
    x, y, l, h = redimensionner_cadre(CADRE, "bd", (0, 0), TAILLE)
    assert (x, y) == (1000, 1000)
    assert l == 60
