"""Onglet « Étudiants » : import Excel, tableau, ajout / modification / suppression."""

from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from etudiants import (
    detecter_colonnes,
    extraire_etudiants,
    lettre_colonne,
    lire_excel,
)
from model import Student


class DialogueEtudiant(QDialog):
    """Saisie du prénom et du nom d'un étudiant (ajout ou modification)."""

    def __init__(self, parent, titre, prenom="", nom=""):
        super().__init__(parent)
        self.setWindowTitle(titre)
        self.champ_prenom = QLineEdit(prenom)
        self.champ_nom = QLineEdit(nom)

        boutons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)

        form = QFormLayout(self)
        form.addRow("Prénom :", self.champ_prenom)
        form.addRow("Nom :", self.champ_nom)
        form.addRow(boutons)

    def accept(self):
        if not self.prenom() and not self.nom():
            QMessageBox.warning(self, "Saisie incomplète", "Indiquez au moins un prénom ou un nom.")
            return  # la fenêtre reste ouverte
        super().accept()

    def prenom(self):
        return self.champ_prenom.text().strip()

    def nom(self):
        return self.champ_nom.text().strip()


class DialogueColonnes(QDialog):
    """Choix manuel des colonnes quand la détection automatique a échoué."""

    def __init__(self, parent, entetes, i_prenom, i_nom):
        super().__init__(parent)
        self.setWindowTitle("Choix des colonnes")
        libelles = [f"{lettre_colonne(i)} : {e or '(sans titre)'}" for i, e in enumerate(entetes)]

        self.combo_prenom = QComboBox()
        self.combo_nom = QComboBox()
        for combo, indice in ((self.combo_prenom, i_prenom), (self.combo_nom, i_nom)):
            combo.addItems(libelles)
            if indice is not None:
                combo.setCurrentIndex(indice)

        boutons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)

        form = QFormLayout(self)
        form.addRow(QLabel("Colonnes non reconnues automatiquement.\nIndiquez-les :"))
        form.addRow("Colonne du prénom :", self.combo_prenom)
        form.addRow("Colonne du nom :", self.combo_nom)
        form.addRow(boutons)

    def accept(self):
        if self.combo_prenom.currentIndex() == self.combo_nom.currentIndex():
            QMessageBox.warning(self, "Choix invalide", "Choisissez deux colonnes différentes.")
            return
        super().accept()

    def indices(self):
        return self.combo_prenom.currentIndex(), self.combo_nom.currentIndex()


class OngletEtudiants(QWidget):
    def __init__(self, projet, parent=None):
        super().__init__(parent)
        # La vérité est dans projet.students ; le tableau n'en est qu'un affichage,
        # reconstruit par rafraichir() après chaque modification.
        self.projet = projet

        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Prénom", "Nom"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)

        self.bouton_importer = QPushButton("Importer un fichier Excel…")
        self.bouton_ajouter = QPushButton("Ajouter…")
        self.bouton_modifier = QPushButton("Modifier…")
        self.bouton_supprimer = QPushButton("Supprimer")
        self.compteur = QLabel()

        barre = QHBoxLayout()
        for bouton in (self.bouton_importer, self.bouton_ajouter,
                       self.bouton_modifier, self.bouton_supprimer):
            barre.addWidget(bouton)
        barre.addStretch()
        barre.addWidget(self.compteur)

        layout = QVBoxLayout(self)
        layout.addLayout(barre)
        layout.addWidget(self.table)

        self.bouton_importer.clicked.connect(self.importer)
        self.bouton_ajouter.clicked.connect(self.ajouter)
        self.bouton_modifier.clicked.connect(self.modifier)
        self.bouton_supprimer.clicked.connect(self.supprimer)
        self.table.cellDoubleClicked.connect(self.modifier)

        self.rafraichir()

    # ----- affichage -----

    def rafraichir(self):
        etudiants = self.projet.students
        self.table.setRowCount(len(etudiants))
        for ligne, etudiant in enumerate(etudiants):
            self.table.setItem(ligne, 0, QTableWidgetItem(etudiant.prenom))
            self.table.setItem(ligne, 1, QTableWidgetItem(etudiant.nom))
        self.compteur.setText(f"{len(etudiants)} étudiant(s)")

    def lignes_selectionnees(self):
        return sorted({index.row() for index in self.table.selectedIndexes()})

    # ----- actions -----

    def importer(self):
        chemin, _ = QFileDialog.getOpenFileName(
            self, "Importer la liste des étudiants", "", "Fichiers Excel (*.xlsx *.xlsm)"
        )
        if not chemin:
            return

        try:
            entetes, lignes = lire_excel(chemin)
        except Exception as e:  # fichier ouvert dans Excel, corrompu, pas un Excel...
            QMessageBox.critical(self, "Erreur de lecture", f"Impossible de lire le fichier :\n{e}")
            return
        if not entetes or len(entetes) < 2:
            QMessageBox.warning(self, "Fichier vide", "Le fichier ne contient pas au moins deux colonnes.")
            return

        i_prenom, i_nom = detecter_colonnes(entetes)
        if i_prenom is None or i_nom is None:
            dialogue = DialogueColonnes(self, entetes, i_prenom, i_nom)
            if dialogue.exec() != QDialog.DialogCode.Accepted:
                return
            i_prenom, i_nom = dialogue.indices()

        existants = self.projet.students
        if existants:
            choix = QMessageBox(self)
            choix.setWindowTitle("Liste existante")
            choix.setText(f"Le trombinoscope contient déjà {len(existants)} étudiant(s).")
            bouton_ajouter = choix.addButton("Ajouter à la liste", QMessageBox.ButtonRole.AcceptRole)
            bouton_remplacer = choix.addButton("Remplacer la liste", QMessageBox.ButtonRole.DestructiveRole)
            choix.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
            choix.exec()
            if choix.clickedButton() == bouton_remplacer:
                existants = []
            elif choix.clickedButton() != bouton_ajouter:
                return

        nouveaux, nb_vides, doublons = extraire_etudiants(lignes, i_prenom, i_nom, existants)
        self.projet.students = list(existants) + nouveaux
        self.rafraichir()

        bilan = f"{len(nouveaux)} étudiant(s) importé(s)."
        if nb_vides:
            bilan += f"\n{nb_vides} ligne(s) vide(s) ignorée(s)."
        if doublons:
            bilan += f"\n{len(doublons)} doublon(s) ignoré(s) : " + ", ".join(doublons)
        QMessageBox.information(self, "Import terminé", bilan)

    def ajouter(self):
        dialogue = DialogueEtudiant(self, "Ajouter un étudiant")
        if dialogue.exec() == QDialog.DialogCode.Accepted:
            self.projet.students.append(Student(dialogue.prenom(), dialogue.nom()))
            self.rafraichir()
            self.table.selectRow(len(self.projet.students) - 1)

    def modifier(self):
        lignes = self.lignes_selectionnees()
        if len(lignes) != 1:
            QMessageBox.information(self, "Modifier", "Sélectionnez un (seul) étudiant.")
            return
        etudiant = self.projet.students[lignes[0]]
        dialogue = DialogueEtudiant(self, "Modifier un étudiant", etudiant.prenom, etudiant.nom)
        if dialogue.exec() == QDialog.DialogCode.Accepted:
            etudiant.prenom = dialogue.prenom()
            etudiant.nom = dialogue.nom()
            self.rafraichir()
            self.table.selectRow(lignes[0])

    def supprimer(self):
        lignes = self.lignes_selectionnees()
        if not lignes:
            QMessageBox.information(self, "Supprimer", "Sélectionnez au moins un étudiant.")
            return
        reponse = QMessageBox.question(
            self, "Supprimer", f"Supprimer {len(lignes)} étudiant(s) ?"
        )
        if reponse != QMessageBox.StandardButton.Yes:
            return
        # On supprime en partant de la fin pour ne pas décaler les indices restants.
        for ligne in reversed(lignes):
            del self.projet.students[ligne]
        self.rafraichir()
