import sys
from pathlib import Path

from PyQt6.QtCore import QStandardPaths
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

import model
from model import TrombiProject, lister_projets, verifier_nom
from trombi_window import TrombiWindow

# Fichiers FOURNIS avec l'application (icône, classifieur de Haar) : ils sont
# à côté du programme. Path(__file__) et pas os.getcwd() : le répertoire
# courant dépend de la façon dont le programme est lancé (raccourci,
# double-clic, terminal...), alors que __file__ désigne toujours ce fichier
# (ou, une fois compilé par Nuitka, le dossier de l'exécutable).
DOSSIER_APPLICATION = Path(__file__).parent
ICONE = DOSSIER_APPLICATION / "assets" / "icone.ico"


def dossier_donnees():
    """Données de l'UTILISATEUR : dans ses Documents.

    Une fois installé dans C:\\Program Files, le programme n'a pas le droit
    d'écrire dans son propre dossier. QStandardPaths renvoie le vrai dossier
    Documents, même s'il a été déplacé (OneDrive, autre disque...), ce que
    Path.home() / "Documents" ne garantit pas.
    """
    documents = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
    return Path(documents) / "Trombinoscopes"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Trombinoscope")
        self.resize(500, 400)

        # Fenêtres de trombinoscopes ouvertes, par nom de projet.
        # On garde une référence, sinon Python détruirait la fenêtre aussitôt.
        self.fenetres = {}

        self.liste = QListWidget()
        self.bouton_nouveau = QPushButton("Nouveau…")
        self.bouton_ouvrir = QPushButton("Ouvrir")

        boutons = QHBoxLayout()
        boutons.addWidget(self.bouton_nouveau)
        boutons.addWidget(self.bouton_ouvrir)

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Trombinoscopes existants :"))
        layout.addWidget(self.liste)
        layout.addLayout(boutons)
        emplacement = QLabel(f"Dossier des données : {model.TROMBI_DIR}")
        emplacement.setStyleSheet("color: gray;")
        emplacement.setWordWrap(True)
        layout.addWidget(emplacement)

        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        # Signaux -> slots
        self.bouton_nouveau.clicked.connect(self.nouveau)
        self.bouton_ouvrir.clicked.connect(self.ouvrir_selection)
        self.liste.itemDoubleClicked.connect(self.ouvrir_selection)

        self.rafraichir()

    def rafraichir(self):
        self.liste.clear()
        self.liste.addItems(lister_projets())

    def nouveau(self):
        nom, ok = QInputDialog.getText(self, "Nouveau trombinoscope", "Nom :")
        if not ok:
            return  # l'utilisateur a annulé
        nom = nom.strip()

        erreur = verifier_nom(nom)
        if erreur:
            QMessageBox.warning(self, "Nom invalide", erreur)
            return
        if nom.lower() in (p.lower() for p in lister_projets()):
            QMessageBox.warning(self, "Nom déjà utilisé", f"« {nom} » existe déjà.")
            return

        projet = TrombiProject(nom)
        try:
            projet.save()
        except OSError as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de créer le dossier :\n{e}")
            return
        self.rafraichir()
        self.ouvrir(nom)

    def ouvrir_selection(self):
        item = self.liste.currentItem()
        if item is None:
            QMessageBox.information(self, "Ouvrir", "Sélectionnez un trombinoscope.")
            return
        self.ouvrir(item.text())

    def ouvrir(self, nom):
        # Déjà ouvert : on remet simplement la fenêtre au premier plan.
        if nom in self.fenetres:
            fenetre = self.fenetres[nom]
            fenetre.raise_()
            fenetre.activateWindow()
            return

        try:
            projet = TrombiProject.load(nom)
        except Exception as e:  # fichier absent, corrompu, ancienne version...
            QMessageBox.critical(self, "Erreur", f"Impossible d'ouvrir « {nom} » :\n{e}")
            return

        fenetre = TrombiWindow(projet)
        fenetre.ferme.connect(lambda: self.fenetres.pop(nom, None))
        self.fenetres[nom] = fenetre
        fenetre.show()

    def closeEvent(self, event):
        # Fermer les trombinoscopes ouverts déclenche leur sauvegarde (closeEvent).
        for fenetre in list(self.fenetres.values()):
            if not fenetre.close():
                event.ignore()  # une sauvegarde a échoué et l'utilisateur veut rester
                return
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Trombinoscope")
    app.setWindowIcon(QIcon(str(ICONE)))  # icône de toutes les fenêtres
    # À faire avant de créer la fenêtre : elle liste aussitôt les trombinoscopes.
    model.TROMBI_DIR = dossier_donnees()
    fenetre = MainWindow()
    fenetre.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
