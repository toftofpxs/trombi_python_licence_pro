"""Tests de l'éditeur de cadre avec de vrais événements souris (QTest)."""

import pytest
from PIL import Image
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest

from editeur_cadre import ZoneCadre


@pytest.fixture
def zone(app):
    # Original 3000 x 4000 affiché dans un widget 600 x 400 :
    # échelle = min(600/3000, 400/4000) = 0,1 ; image affichée 300 x 400,
    # centrée -> décalage horizontal de (600 - 300) / 2 = 150.
    widget = ZoneCadre(Image.new("RGB", (3000, 4000), "gray"), (1000, 1000, 900, 1200))
    widget.resize(600, 400)
    return widget


def test_conversions(zone):
    assert zone.echelle_et_decalage() == pytest.approx((0.1, 150, 0))
    point = zone.vers_ecran(1000, 1000)
    assert (point.x(), point.y()) == pytest.approx((250, 100))
    assert zone.vers_image(point) == pytest.approx((1000, 1000))


def test_zone_sous(zone):
    assert zone.zone_sous(zone.vers_ecran(1000, 1000)) == "hg"
    assert zone.zone_sous(zone.vers_ecran(1900, 2200)) == "bd"
    assert zone.zone_sous(zone.vers_ecran(1450, 1600)) == "deplacer"
    assert zone.zone_sous(zone.vers_ecran(100, 100)) is None


def glisser(zone, depart, arrivee):
    QTest.mousePress(zone, Qt.MouseButton.LeftButton, pos=depart)
    QTest.mouseMove(zone, arrivee)
    QTest.mouseRelease(zone, Qt.MouseButton.LeftButton, pos=arrivee)


def test_glisser_deplace_le_cadre(zone):
    recus = []
    zone.cadre_modifie.connect(recus.append)
    # 20 px à l'écran vers la droite = 200 px dans l'original (échelle 0,1).
    glisser(zone, QPoint(295, 160), QPoint(315, 160))
    assert zone.cadre == (1200, 1000, 900, 1200)
    assert recus[-1] == zone.cadre


def test_tirer_un_coin_agrandit(zone):
    coin = zone.vers_ecran(1900, 2200).toPoint()
    glisser(zone, coin, coin + QPoint(30, 40))
    x, y, l, h = zone.cadre
    assert (x, y) == (1000, 1000)  # ancre fixe
    assert (l, h) == (1200, 1600)
