"""Fenêtre d'un trombinoscope ouvert, avec ses onglets."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QLabel, QMainWindow, QMessageBox, QTabWidget

from onglet_etudiants import OngletEtudiants
from onglet_export import OngletExport
from onglet_organisation import OngletOrganisation
from onglet_photos import OngletPhotos


class TrombiWindow(QMainWindow):
    # Signal personnalisé, émis quand la fenêtre est fermée (après sauvegarde).
    ferme = pyqtSignal()

    def __init__(self, projet, parent=None):
        super().__init__(parent)
        self.projet = projet
        self.setWindowTitle(f"Trombinoscope — {projet.nom}")
        self.resize(1000, 700)

        self.onglets = QTabWidget()
        self.onglet_etudiants = OngletEtudiants(projet)
        self.onglets.addTab(self.onglet_etudiants, "Étudiants")
        self.onglet_photos = OngletPhotos(projet)
        self.onglets.addTab(self.onglet_photos, "Photos")
        self.onglet_organisation = OngletOrganisation(projet)
        self.onglets.addTab(self.onglet_organisation, "Organisation")
        self.onglet_export = OngletExport(projet)
        self.onglets.addTab(self.onglet_export, "Export")
        self.setCentralWidget(self.onglets)

        # Les onglets Étudiants et Photos modifient le projet : on reconstruit
        # la grille d'organisation chaque fois qu'on l'affiche.
        self.onglets.currentChanged.connect(self.onglet_affiche)

    def onglet_affiche(self, indice):
        if self.onglets.widget(indice) is self.onglet_organisation:
            self.onglet_organisation.rafraichir()
        elif self.onglets.widget(indice) is self.onglet_export:
            self.onglet_export.maj_infos()  # le nombre d'étudiants a pu changer

    def closeEvent(self, event):
        """Redéfinition de QWidget.closeEvent : Qt l'appelle quand la fenêtre
        va se fermer (croix, Alt+F4, close()). On en profite pour sauvegarder."""
        try:
            self.projet.save()
        except OSError as e:
            reponse = QMessageBox.critical(
                self,
                "Erreur de sauvegarde",
                f"Impossible de sauvegarder le trombinoscope :\n{e}\n\n"
                "Fermer quand même (les modifications seront perdues) ?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reponse == QMessageBox.StandardButton.No:
                event.ignore()  # annule la fermeture
                return
        event.accept()
        self.ferme.emit()
