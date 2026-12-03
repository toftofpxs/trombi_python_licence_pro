"""Onglet « Export » : réglages et génération du document Word."""

from pathlib import Path

from PyQt6.QtCore import QStandardPaths, Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from export_word import calculer_mise_en_page, exporter_word
from model import verifier_nom
from organisation import completer


class OngletExport(QWidget):
    def __init__(self, projet, parent=None):
        super().__init__(parent)
        self.projet = projet

        self.champ_titre = QLineEdit(projet.titre_export)
        self.champ_titre.setPlaceholderText(projet.nom)
        self.colonnes = QSpinBox()
        self.colonnes.setRange(1, 10)
        self.colonnes.setValue(projet.nb_colonnes)
        self.sans_photo = QCheckBox("Inclure les étudiants sans photo")
        self.sans_photo.setChecked(True)
        self.infos = QLabel()
        self.bouton_exporter = QPushButton("Exporter en Word…")

        form = QFormLayout()
        form.addRow("Titre du document :", self.champ_titre)
        form.addRow("Nombre de colonnes :", self.colonnes)
        form.addRow("", self.sans_photo)
        form.addRow("Mise en page :", self.infos)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.bouton_exporter, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addStretch()

        self.colonnes.valueChanged.connect(self.maj_infos)
        self.sans_photo.toggled.connect(self.maj_infos)
        self.champ_titre.textChanged.connect(self.retenir_reglages)
        self.colonnes.valueChanged.connect(self.retenir_reglages)
        self.bouton_exporter.clicked.connect(self.exporter)
        self.maj_infos()

    def retenir_reglages(self, *_):
        self.projet.titre_export = self.champ_titre.text().strip()
        self.projet.nb_colonnes = self.colonnes.value()

    def maj_infos(self, *_):
        """Affiche le résultat du calcul de mise en page (utile pour choisir N)."""
        completer(self.projet)
        mise_en_page = calculer_mise_en_page(self.colonnes.value())
        nb = len([e for e in self.projet.students if self.sans_photo.isChecked() or e.photo])
        par_page = mise_en_page.lignes_par_page * self.colonnes.value()
        self.infos.setText(
            f"photos de {mise_en_page.largeur_photo:.1f} × {mise_en_page.hauteur_photo:.1f} cm, "
            f"texte en {mise_en_page.taille_police} pt\n"
            f"{mise_en_page.lignes_par_page} ligne(s) sur la 1re page (≈ {par_page} étudiants) — "
            f"{nb} étudiant(s) à placer"
        )

    def exporter(self):
        completer(self.projet)  # au cas où l'onglet Organisation n'a jamais été ouvert
        documents = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DocumentsLocation)
        nom_fichier = self.projet.nom if verifier_nom(self.projet.nom) is None else "trombinoscope"
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Exporter en Word", str(Path(documents) / f"{nom_fichier}.docx"),
            "Document Word (*.docx)")
        if not chemin:
            return
        if not chemin.lower().endswith(".docx"):
            chemin += ".docx"

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            nb = exporter_word(self.projet, chemin, self.colonnes.value(),
                               self.champ_titre.text().strip() or None,
                               self.sans_photo.isChecked())
        except PermissionError:
            QMessageBox.critical(self, "Export impossible",
                                 "Le fichier est sans doute ouvert dans Word : fermez-le et recommencez.")
            return
        except (OSError, ValueError) as e:
            QMessageBox.critical(self, "Export impossible", str(e))
            return
        finally:
            QApplication.restoreOverrideCursor()

        reponse = QMessageBox.question(
            self, "Export terminé",
            f"{nb} étudiant(s) exporté(s) dans :\n{chemin}\n\nOuvrir le document ?")
        if reponse == QMessageBox.StandardButton.Yes:
            QDesktopServices.openUrl(QUrl.fromLocalFile(chemin))
