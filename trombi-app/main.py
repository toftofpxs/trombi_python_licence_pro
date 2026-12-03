import sys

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

from model import TrombiProject, lister_projets, verifier_nom
from trombi_window import TrombiWindow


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
    fenetre = MainWindow()
    fenetre.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
