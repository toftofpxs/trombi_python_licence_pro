"""Onglet « Organisation » : grille photo + « Prénom NOM », échange par glisser-déposer."""

from PyQt6.QtCore import QByteArray, QMimeData, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QDrag
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from organisation import (
    associer_par_ordre_alphabetique,
    completer,
    echanger,
    echanger_avec_photo_libre,
    etudiants_tries,
    photos_libres,
)
from photos import chemin_recadree
from vignettes import TAILLE_VIGNETTE, vignette

# Type MIME « maison » : seules nos cases acceptent ce qu'on dépose
# (un fichier ou du texte venant d'une autre application est refusé).
MIME_CASE = "application/x-trombi-case"
LARGEUR_CASE = TAILLE_VIGNETTE.width() + 30
HAUTEUR_CASE = TAILLE_VIGNETTE.height() + 55

STYLE_NORMAL = "CaseOrganisation { border: 1px solid #c8c8c8; border-radius: 4px; background: white; }"
STYLE_SURVOL = "CaseOrganisation { border: 2px solid #2f7ed8; border-radius: 4px; background: #e8f1fc; }"


class CaseOrganisation(QFrame):
    """Une case de la grille : la photo (ou un emplacement vide) et un texte.

    `ident` désigne ce que contient la case : 'e:<indice dans projet.students>'
    pour un étudiant, 'p:<nom de fichier>' pour une photo non attribuée.
    """

    depot = pyqtSignal(str, str)  # (ident de la case source, ident de la case cible)

    def __init__(self, ident, chemin_photo, texte, parent=None):
        super().__init__(parent)
        self.ident = ident
        self.a_une_photo = chemin_photo is not None
        self.position_clic = None

        self.setFixedSize(LARGEUR_CASE, HAUTEUR_CASE)
        self.setStyleSheet(STYLE_NORMAL)
        self.setAcceptDrops(True)

        self.image = QLabel()
        self.image.setFixedSize(TAILLE_VIGNETTE)
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if self.a_une_photo:
            self.image.setPixmap(vignette(chemin_photo))
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self.image.setText("(pas de photo)")
            self.image.setStyleSheet("border: 2px dashed #bbbbbb; color: #999999;")

        self.texte = QLabel(texte)
        self.texte.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.texte.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.image, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.texte)

    # ----- côté source : on commence à glisser -----

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.a_une_photo:
            self.position_clic = event.position().toPoint()

    def mouseMoveEvent(self, event):
        if self.position_clic is None:
            return
        # On ne démarre le glisser qu'après quelques pixels : un simple clic
        # (avec un léger tremblement de la souris) ne doit pas déclencher de drag.
        distance = (event.position().toPoint() - self.position_clic).manhattanLength()
        if distance < QApplication.startDragDistance():
            return
        self.position_clic = None

        donnees = QMimeData()
        donnees.setData(MIME_CASE, QByteArray(self.ident.encode()))
        drag = QDrag(self)
        drag.setMimeData(donnees)
        drag.setPixmap(self.image.pixmap().scaledToWidth(70))
        drag.exec(Qt.DropAction.MoveAction)  # bloque jusqu'au lâcher de la souris

    def mouseReleaseEvent(self, event):
        self.position_clic = None

    # ----- côté cible : on reçoit ce qui est déposé -----

    def dragEnterEvent(self, event):
        donnees = event.mimeData()
        if donnees.hasFormat(MIME_CASE) and bytes(donnees.data(MIME_CASE)).decode() != self.ident:
            event.acceptProposedAction()  # sinon Qt affiche le curseur « interdit »
            self.setStyleSheet(STYLE_SURVOL)

    def dragLeaveEvent(self, event):
        self.setStyleSheet(STYLE_NORMAL)

    def dropEvent(self, event):
        self.setStyleSheet(STYLE_NORMAL)
        source = bytes(event.mimeData().data(MIME_CASE)).decode()
        event.acceptProposedAction()
        self.depot.emit(source, self.ident)


class OngletOrganisation(QWidget):
    def __init__(self, projet, parent=None):
        super().__init__(parent)
        self.projet = projet
        self.nb_colonnes = 0

        self.bouton_alpha = QPushButton("Réassocier par ordre alphabétique")
        self.resume = QLabel()
        barre = QHBoxLayout()
        barre.addWidget(self.bouton_alpha)
        barre.addStretch()
        barre.addWidget(self.resume)

        self.grille = QGridLayout()
        self.grille.setSpacing(8)
        self.titre_libres = QLabel()
        self.grille_libres = QGridLayout()
        self.grille_libres.setSpacing(8)

        contenu = QWidget()
        colonne = QVBoxLayout(contenu)
        colonne.addLayout(self.grille)
        colonne.addSpacing(16)
        colonne.addWidget(self.titre_libres)
        colonne.addLayout(self.grille_libres)
        colonne.addStretch()

        self.defilement = QScrollArea()
        self.defilement.setWidgetResizable(True)
        self.defilement.setWidget(contenu)

        layout = QVBoxLayout(self)
        layout.addLayout(barre)
        layout.addWidget(QLabel("Glissez une photo sur une autre case pour les échanger."))
        layout.addWidget(self.defilement)

        self.bouton_alpha.clicked.connect(self.reassocier)
        self.rafraichir()

    # ----- affichage -----

    def colonnes_possibles(self):
        largeur = self.defilement.viewport().width() - 20
        return max(1, largeur // (LARGEUR_CASE + self.grille.spacing()))

    @staticmethod
    def vider(grille):
        while grille.count():
            widget = grille.takeAt(0).widget()
            # deleteLater et pas une destruction immédiate : la case peut être
            # celle dont on est en train d'exécuter dropEvent / drag.exec().
            widget.deleteLater()

    def nouvelle_case(self, ident, nom_photo, texte):
        chemin = chemin_recadree(self.projet.folder(), nom_photo) if nom_photo else None
        case = CaseOrganisation(ident, chemin, texte)
        case.depot.connect(self.deposer)
        return case

    def rafraichir(self):
        completer(self.projet)  # photos libres -> étudiants sans photo
        self.nb_colonnes = self.colonnes_possibles()
        self.vider(self.grille)
        self.vider(self.grille_libres)

        indices = {id(e): i for i, e in enumerate(self.projet.students)}
        etudiants = etudiants_tries(self.projet)
        for rang, etudiant in enumerate(etudiants):
            texte = f"{etudiant.prenom} {etudiant.nom.upper()}".strip()
            case = self.nouvelle_case(f"e:{indices[id(etudiant)]}", etudiant.photo, texte)
            self.grille.addWidget(case, *divmod(rang, self.nb_colonnes))

        libres = photos_libres(self.projet)
        for rang, nom in enumerate(libres):
            case = self.nouvelle_case(f"p:{nom}", nom, nom)
            self.grille_libres.addWidget(case, *divmod(rang, self.nb_colonnes))
        self.titre_libres.setText(f"<b>Photos non attribuées ({len(libres)})</b>")
        self.titre_libres.setVisible(bool(libres))

        sans_photo = sum(1 for e in etudiants if e.photo is None)
        texte = f"{len(etudiants)} étudiant(s), {len(self.projet.photos)} photo(s)"
        if sans_photo:
            texte += f" — {sans_photo} sans photo"
        self.resume.setText(texte)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.colonnes_possibles() != self.nb_colonnes:
            self.rafraichir()

    # ----- actions -----

    def element(self, ident):
        """'e:3' -> ('e', le Student n°3) ; 'p:a.jpg' -> ('p', 'a.jpg')."""
        genre, valeur = ident.split(":", 1)
        if genre == "e":
            return genre, self.projet.students[int(valeur)]
        return genre, valeur

    def deposer(self, source, cible):
        (genre_s, s), (genre_c, c) = self.element(source), self.element(cible)
        if genre_s == "e" and genre_c == "e":
            echanger(s, c)
        elif genre_s == "e" and genre_c == "p":
            echanger_avec_photo_libre(s, c)
        elif genre_s == "p" and genre_c == "e":
            echanger_avec_photo_libre(c, s)
        else:
            return  # photo libre sur photo libre : rien à faire
        self.sauvegarder()
        # On reconstruit la grille APRÈS la fin du dropEvent en cours.
        QTimer.singleShot(0, self.rafraichir)

    def reassocier(self):
        reponse = QMessageBox.question(
            self, "Réassocier",
            "Associer à nouveau les photos aux étudiants dans l'ordre alphabétique ?\n"
            "Les échanges faits à la main seront perdus.",
        )
        if reponse == QMessageBox.StandardButton.Yes:
            associer_par_ordre_alphabetique(self.projet)
            self.sauvegarder()
            self.rafraichir()

    def sauvegarder(self):
        try:
            self.projet.save()
        except OSError as e:
            QMessageBox.critical(self, "Erreur de sauvegarde", str(e))
