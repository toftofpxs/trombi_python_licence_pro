"""Onglet « Photos » : import (dossier ou fichiers), liste ou grille, aperçu,
recadrage manuel, suppression."""

from pathlib import Path

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from editeur_cadre import DialogueRecadrage
from photos import (
    charger_image,
    chemin_original,
    chemin_recadree,
    est_une_image,
    generer_photo,
    importer_photo,
    supprimer_photo,
)
from vignettes import TAILLE_VIGNETTE, vignette

TAILLE_APERCU = (360, 480)
TAILLE_ICONE_LISTE = QSize(24, 32)


class OngletPhotos(QWidget):
    def __init__(self, projet, parent=None):
        super().__init__(parent)
        self.projet = projet

        self.liste = QListWidget()
        self.liste.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.liste.setMovement(QListWidget.Movement.Static)  # pas de déplacement à la souris
        self.liste.setResizeMode(QListWidget.ResizeMode.Adjust)  # la grille se réorganise
        self.liste.setTextElideMode(Qt.TextElideMode.ElideMiddle)

        self.apercu = QLabel("Sélectionnez une photo")
        self.apercu.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.apercu.setFixedSize(*TAILLE_APERCU)
        self.apercu.setStyleSheet("border: 1px solid gray; background: #f4f4f4;")
        self.infos = QLabel()
        self.infos.setWordWrap(True)
        self.infos.setFixedWidth(TAILLE_APERCU[0])

        self.bouton_dossier = QPushButton("Importer un dossier…")
        self.bouton_fichiers = QPushButton("Ajouter des photos…")
        self.bouton_recadrer = QPushButton("Recadrer…")
        self.bouton_supprimer = QPushButton("Supprimer")
        self.bouton_vue = QPushButton("Vue grille")
        self.bouton_vue.setCheckable(True)  # bouton à deux états (enfoncé ou non)
        self.compteur = QLabel()

        barre = QHBoxLayout()
        for bouton in (self.bouton_dossier, self.bouton_fichiers, self.bouton_recadrer,
                       self.bouton_supprimer, self.bouton_vue):
            barre.addWidget(bouton)
        barre.addStretch()
        barre.addWidget(self.compteur)

        colonne_apercu = QVBoxLayout()
        colonne_apercu.addWidget(self.apercu)
        colonne_apercu.addWidget(self.infos)
        colonne_apercu.addStretch()

        centre = QHBoxLayout()
        centre.addWidget(self.liste)
        centre.addLayout(colonne_apercu)

        layout = QVBoxLayout(self)
        layout.addLayout(barre)
        layout.addLayout(centre)

        self.bouton_dossier.clicked.connect(self.importer_dossier)
        self.bouton_fichiers.clicked.connect(self.ajouter_fichiers)
        self.bouton_recadrer.clicked.connect(self.recadrer)
        self.bouton_supprimer.clicked.connect(self.supprimer)
        self.bouton_vue.toggled.connect(self.changer_vue)
        self.liste.currentItemChanged.connect(self.afficher_apercu)
        self.liste.itemDoubleClicked.connect(self.recadrer)

        self.changer_vue(False)
        self.rafraichir()

    # ----- affichage -----

    def changer_vue(self, grille):
        """Le même QListWidget sert aux deux vues : seul son mode change."""
        if grille:
            self.liste.setViewMode(QListWidget.ViewMode.IconMode)
            self.liste.setIconSize(TAILLE_VIGNETTE)
            self.liste.setGridSize(TAILLE_VIGNETTE + QSize(24, 40))  # place pour le nom
            self.liste.setWordWrap(True)
        else:
            self.liste.setViewMode(QListWidget.ViewMode.ListMode)
            self.liste.setIconSize(TAILLE_ICONE_LISTE)
            self.liste.setGridSize(QSize())  # pas de grille
            self.liste.setWordWrap(False)
        self.bouton_vue.setText("Vue liste" if grille else "Vue grille")

    def vignette(self, nom):
        return QIcon(vignette(chemin_recadree(self.projet.folder(), nom)))

    def rafraichir(self):
        courant = self.liste.currentItem()
        nom_courant = courant.data(Qt.ItemDataRole.UserRole) if courant else None

        self.liste.clear()
        for nom in self.projet.photos:
            item = QListWidgetItem(self.vignette(nom), nom)
            item.setData(Qt.ItemDataRole.UserRole, nom)  # le vrai nom, sans le « ⚠ »
            alerte = self.projet.alertes.get(nom)
            if alerte:
                item.setText(f"⚠ {nom}")
                item.setToolTip(alerte)
            self.liste.addItem(item)
            if nom == nom_courant:
                self.liste.setCurrentItem(item)  # on garde la sélection

        nb_alertes = len(self.projet.alertes)
        texte = f"{len(self.projet.photos)} photo(s)"
        if nb_alertes:
            texte += f" — {nb_alertes} à vérifier"
        self.compteur.setText(texte)
        self.afficher_apercu(self.liste.currentItem())

    def afficher_apercu(self, item, _precedent=None):
        if item is None:
            self.apercu.setPixmap(QPixmap())
            self.apercu.setText("Sélectionnez une photo")
            self.infos.clear()
            return
        nom = item.data(Qt.ItemDataRole.UserRole)
        chemin = chemin_recadree(self.projet.folder(), nom)
        pixmap = QPixmap(str(chemin))
        if pixmap.isNull():
            self.apercu.setText("Fichier introuvable")
        else:
            self.apercu.setPixmap(pixmap.scaled(
                *TAILLE_APERCU,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ))
        infos = f"<b>{nom}</b>"
        if chemin.exists():
            infos += f"<br>{pixmap.width()} × {pixmap.height()} px, {chemin.stat().st_size // 1024} Ko"
        alerte = self.projet.alertes.get(nom)
        if alerte:
            infos += f"<br><span style='color:#b35c00'>⚠ {alerte}</span>"
        self.infos.setText(infos)

    def noms_selectionnes(self):
        return [item.data(Qt.ItemDataRole.UserRole) for item in self.liste.selectedItems()]

    # ----- actions -----

    def importer_dossier(self):
        dossier = QFileDialog.getExistingDirectory(self, "Dossier de photos")
        if not dossier:
            return
        chemins = sorted(p for p in Path(dossier).iterdir() if p.is_file() and est_une_image(p))
        if not chemins:
            QMessageBox.information(self, "Import", "Aucune image dans ce dossier.")
            return
        self.importer(chemins)

    def ajouter_fichiers(self):
        extensions = "*.jpg *.jpeg *.png *.bmp *.webp *.tif *.tiff"
        chemins, _ = QFileDialog.getOpenFileNames(
            self, "Ajouter des photos", "", f"Images ({extensions})"
        )
        if chemins:
            self.importer([Path(c) for c in chemins])

    def importer(self, chemins):
        # La détection prend ~0,5 s par photo : sans cette fenêtre, l'interface
        # paraîtrait figée. setValue() d'une QProgressDialog modale traite les
        # événements en attente (affichage, clic sur Annuler).
        progression = QProgressDialog("Import des photos…", "Annuler", 0, len(chemins), self)
        progression.setWindowTitle("Import")
        progression.setWindowModality(Qt.WindowModality.WindowModal)
        progression.setMinimumDuration(0)

        importees, nb_alertes, erreurs = 0, 0, []
        for i, chemin in enumerate(chemins):
            progression.setLabelText(f"{chemin.name}  ({i + 1}/{len(chemins)})")
            progression.setValue(i)
            if progression.wasCanceled():
                break
            try:
                nom, cadre, alerte = importer_photo(chemin, self.projet.folder())
            except Exception as e:  # fichier illisible, pas une image, disque plein...
                erreurs.append(f"{chemin.name} : {e}")
                continue
            self.projet.photos.append(nom)
            self.projet.crops[nom] = cadre
            if alerte:
                self.projet.alertes[nom] = alerte
                nb_alertes += 1
            importees += 1
        progression.setValue(len(chemins))

        self.sauvegarder()
        self.rafraichir()

        bilan = f"{importees} photo(s) importée(s)."
        if nb_alertes:
            bilan += f"\n{nb_alertes} photo(s) à vérifier (marquées ⚠)."
        if erreurs:
            bilan += "\n\nErreurs :\n" + "\n".join(erreurs)
        QMessageBox.information(self, "Import terminé", bilan)

    def recadrer(self, *_):
        item = self.liste.currentItem()
        if item is None:
            QMessageBox.information(self, "Recadrer", "Sélectionnez une photo.")
            return
        nom = item.data(Qt.ItemDataRole.UserRole)

        try:
            image = charger_image(chemin_original(self.projet.folder(), nom))
        except OSError as e:
            QMessageBox.critical(self, "Recadrer", f"Original illisible :\n{e}")
            return

        dialogue = DialogueRecadrage(image, self.projet.crops[nom], nom, self)
        if dialogue.exec() != QDialog.DialogCode.Accepted:
            return

        # Le résultat est recalculé à partir de l'ORIGINAL (pas de la photo déjà
        # recadrée et compressée : on perdrait de la qualité à chaque fois).
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            generer_photo(self.projet.folder(), nom, dialogue.cadre())
        except OSError as e:
            QMessageBox.critical(self, "Recadrer", f"Impossible d'écrire la photo :\n{e}")
            return
        finally:
            QApplication.restoreOverrideCursor()

        self.projet.crops[nom] = dialogue.cadre()
        self.projet.alertes.pop(nom, None)  # vérifiée à la main : plus d'alerte
        self.sauvegarder()
        self.rafraichir()

    def supprimer(self):
        noms = self.noms_selectionnes()
        if not noms:
            QMessageBox.information(self, "Supprimer", "Sélectionnez au moins une photo.")
            return
        reponse = QMessageBox.question(
            self, "Supprimer",
            f"Supprimer {len(noms)} photo(s) ?\nL'original et la photo recadrée seront effacés.",
        )
        if reponse != QMessageBox.StandardButton.Yes:
            return
        for nom in noms:
            self.projet.retirer_photo(nom)
            supprimer_photo(self.projet.folder(), nom)
        self.sauvegarder()
        self.rafraichir()

    def sauvegarder(self):
        # Les fichiers sont déjà sur le disque : on enregistre le projet tout de
        # suite pour qu'il reste cohérent avec eux même en cas de plantage.
        try:
            self.projet.save()
        except OSError as e:
            QMessageBox.critical(self, "Erreur de sauvegarde", str(e))
