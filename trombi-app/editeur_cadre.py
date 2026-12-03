"""Éditeur de cadre : on déplace / redimensionne le cadre à la souris sur l'original."""

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from photos import cadre_automatique, deplacer_cadre, redimensionner_cadre

COTE_AFFICHAGE = 1600  # l'image affichée est une copie réduite (mémoire, vitesse)
RAYON_POIGNEE = 8  # en pixels écran
TAILLE_RESULTAT = (240, 320)

CURSEURS = {
    "hg": Qt.CursorShape.SizeFDiagCursor, "bd": Qt.CursorShape.SizeFDiagCursor,
    "hd": Qt.CursorShape.SizeBDiagCursor, "bg": Qt.CursorShape.SizeBDiagCursor,
    "deplacer": Qt.CursorShape.SizeAllCursor,
}


def pil_vers_qimage(image):
    """Convertit une image Pillow RVB en QImage (copie : Qt ne garde pas les octets)."""
    donnees = image.tobytes("raw", "RGB")
    return QImage(donnees, image.width, image.height, 3 * image.width,
                  QImage.Format.Format_RGB888).copy()


class ZoneCadre(QWidget):
    """Affiche l'original réduit à la taille du widget, et le cadre par-dessus.

    Le cadre est toujours stocké en coordonnées de l'image ORIGINALE (en pixels),
    seul l'affichage est à l'échelle de l'écran.
    """

    cadre_modifie = pyqtSignal(tuple)

    def __init__(self, image, cadre, parent=None):
        super().__init__(parent)
        self.taille_image = image.size  # taille de l'original
        apercu = image.copy()
        apercu.thumbnail((COTE_AFFICHAGE, COTE_AFFICHAGE))
        self.pixmap = QPixmap.fromImage(pil_vers_qimage(apercu))
        self.cadre = tuple(cadre)

        self.action = None  # None, "deplacer" ou un coin ("hg", "hd", "bg", "bd")
        self.depart_souris = None  # point image au moment du clic
        self.depart_cadre = None  # cadre au moment du clic

        self.setMouseTracking(True)  # mouseMoveEvent même sans bouton (curseur)
        self.setMinimumSize(400, 400)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    # ----- conversions écran <-> image (Q5.1) -----

    def echelle_et_decalage(self):
        """L'image est réduite pour tenir dans le widget (même facteur en x et y)
        puis centrée : on renvoie ce facteur et la position de son coin haut-gauche."""
        largeur_image, hauteur_image = self.taille_image
        echelle = min(self.width() / largeur_image, self.height() / hauteur_image)
        decalage_x = (self.width() - largeur_image * echelle) / 2
        decalage_y = (self.height() - hauteur_image * echelle) / 2
        return echelle, decalage_x, decalage_y

    def vers_image(self, point):
        """Point du widget (pixels écran) -> point de l'image originale."""
        echelle, dx, dy = self.echelle_et_decalage()
        return (point.x() - dx) / echelle, (point.y() - dy) / echelle

    def vers_ecran(self, x, y):
        """Point de l'image originale -> point du widget."""
        echelle, dx, dy = self.echelle_et_decalage()
        return QPointF(x * echelle + dx, y * echelle + dy)

    def rect_ecran_cadre(self):
        x, y, largeur, hauteur = self.cadre
        return QRectF(self.vers_ecran(x, y), self.vers_ecran(x + largeur, y + hauteur))

    def coins_ecran(self):
        r = self.rect_ecran_cadre()
        return {"hg": r.topLeft(), "hd": r.topRight(), "bg": r.bottomLeft(), "bd": r.bottomRight()}

    def zone_sous(self, point):
        """Que ferait un clic ici ? un coin, 'deplacer' (dans le cadre) ou None."""
        for coin, position in self.coins_ecran().items():
            if abs(point.x() - position.x()) <= RAYON_POIGNEE * 1.5 and \
               abs(point.y() - position.y()) <= RAYON_POIGNEE * 1.5:
                return coin
        if self.rect_ecran_cadre().contains(point):
            return "deplacer"
        return None

    # ----- modification -----

    def set_cadre(self, cadre):
        self.cadre = tuple(cadre)
        self.update()  # demande un nouveau paintEvent
        self.cadre_modifie.emit(self.cadre)

    # ----- événements souris -----

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        self.action = self.zone_sous(event.position())
        self.depart_souris = self.vers_image(event.position())
        self.depart_cadre = self.cadre

    def mouseMoveEvent(self, event):
        position = event.position()
        if self.action is None:
            # Aucun bouton enfoncé : on adapte juste le curseur à ce qui est survolé.
            zone = self.zone_sous(position)
            self.setCursor(CURSEURS.get(zone, Qt.CursorShape.ArrowCursor))
            return

        x, y = self.vers_image(position)
        if self.action == "deplacer":
            dx, dy = x - self.depart_souris[0], y - self.depart_souris[1]
            self.set_cadre(deplacer_cadre(self.depart_cadre, dx, dy, self.taille_image))
        else:
            self.set_cadre(redimensionner_cadre(self.depart_cadre, self.action, (x, y),
                                                self.taille_image))

    def mouseReleaseEvent(self, event):
        self.action = None

    # ----- dessin -----

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.fillRect(self.rect(), QColor("#303030"))

        echelle, dx, dy = self.echelle_et_decalage()
        largeur_image, hauteur_image = self.taille_image
        zone_image = QRectF(dx, dy, largeur_image * echelle, hauteur_image * echelle)
        painter.drawPixmap(zone_image, self.pixmap, QRectF(self.pixmap.rect()))

        # Assombrit tout ce qui est hors du cadre : image moins cadre (règle pair-impair).
        cadre = self.rect_ecran_cadre()
        masque = QPainterPath()
        masque.addRect(zone_image)
        masque.addRect(cadre)
        painter.fillPath(masque, QColor(0, 0, 0, 140))

        # Cadre, lignes des tiers, poignées.
        painter.setPen(QPen(QColor("white"), 2))
        painter.drawRect(cadre)
        painter.setPen(QPen(QColor(255, 255, 255, 90), 1))
        for i in (1, 2):
            x = cadre.left() + cadre.width() * i / 3
            y = cadre.top() + cadre.height() * i / 3
            painter.drawLine(QPointF(x, cadre.top()), QPointF(x, cadre.bottom()))
            painter.drawLine(QPointF(cadre.left(), y), QPointF(cadre.right(), y))
        painter.setPen(QPen(QColor("black"), 1))
        painter.setBrush(QColor("white"))
        for position in self.coins_ecran().values():
            painter.drawRect(QRectF(position.x() - RAYON_POIGNEE, position.y() - RAYON_POIGNEE,
                                    2 * RAYON_POIGNEE, 2 * RAYON_POIGNEE))
        painter.end()


class DialogueRecadrage(QDialog):
    """Fenêtre de recadrage : l'original avec le cadre, et l'aperçu du résultat."""

    def __init__(self, image, cadre, titre, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Recadrer — {titre}")
        self.resize(1100, 750)
        self.image = image

        self.zone = ZoneCadre(image, cadre)
        self.resultat = QLabel()
        self.resultat.setFixedSize(*TAILLE_RESULTAT)
        self.resultat.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.resultat.setStyleSheet("border: 1px solid gray;")

        aide = QLabel("Glissez le cadre pour le déplacer,\nses coins pour le redimensionner.")
        self.bouton_auto = QPushButton("Cadre automatique")
        bouton_annuler = QPushButton("Annuler")
        bouton_valider = QPushButton("Valider")
        bouton_valider.setDefault(True)

        colonne = QVBoxLayout()
        colonne.addWidget(QLabel("Résultat :"))
        colonne.addWidget(self.resultat)
        colonne.addWidget(aide)
        colonne.addStretch()
        colonne.addWidget(self.bouton_auto)
        colonne.addWidget(bouton_annuler)
        colonne.addWidget(bouton_valider)

        layout = QHBoxLayout(self)
        layout.addWidget(self.zone, stretch=1)
        layout.addLayout(colonne)

        self.zone.cadre_modifie.connect(self.maj_resultat)
        self.bouton_auto.clicked.connect(self.cadre_auto)
        bouton_annuler.clicked.connect(self.reject)
        bouton_valider.clicked.connect(self.accept)
        self.maj_resultat(self.zone.cadre)

    def cadre(self):
        return self.zone.cadre

    def maj_resultat(self, cadre):
        """Aperçu instantané, découpé dans l'image réduite affichée (pas dans
        l'original : trop lent à chaque mouvement de souris)."""
        pixmap = self.zone.pixmap
        rapport = pixmap.width() / self.zone.taille_image[0]
        x, y, largeur, hauteur = (round(v * rapport) for v in cadre)
        morceau = pixmap.copy(x, y, largeur, hauteur)
        self.resultat.setPixmap(morceau.scaled(
            *TAILLE_RESULTAT, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation))

    def cadre_auto(self):
        cadre, _alerte = cadre_automatique(self.image)
        self.zone.set_cadre(cadre)
