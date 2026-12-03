"""Modèle de données du trombinoscope (aucune dépendance à l'interface)."""

import pickle
from pathlib import Path

# Dossier racine où sont rangés tous les trombinoscopes.
# Valeur par défaut seulement : main.py la remplace au démarrage par le dossier
# Documents/Trombinoscopes de l'utilisateur (voir dossier_donnees()).
TROMBI_DIR = Path(__file__).parent / "trombi"

# Caractères interdits dans un nom de dossier Windows.
CARACTERES_INTERDITS = '<>:"/\\|?*'
# Noms réservés par Windows (même avec une extension : "CON.txt" est interdit).
NOMS_RESERVES = {"CON", "PRN", "AUX", "NUL"} | {
    f"{p}{i}" for p in ("COM", "LPT") for i in range(1, 10)
}


def verifier_nom(nom):
    """Renvoie un message d'erreur si `nom` ne peut pas servir de nom de dossier,
    ou None s'il est valide."""
    if not nom.strip():
        return "Le nom ne peut pas être vide."
    interdits = sorted({c for c in nom if c in CARACTERES_INTERDITS or ord(c) < 32})
    if interdits:
        return "Caractères interdits : " + " ".join(repr(c) for c in interdits)
    if nom != nom.strip() or nom.endswith("."):
        return "Le nom ne doit pas commencer ou finir par un espace, ni finir par un point."
    if nom.split(".")[0].upper() in NOMS_RESERVES:
        return f"« {nom} » est un nom réservé par Windows."
    return None


def lister_projets(base_dir=None):
    """Noms des trombinoscopes existants (sous-dossiers contenant un projet.pkl)."""
    base_dir = Path(base_dir or TROMBI_DIR)
    if not base_dir.is_dir():
        return []
    return sorted(
        (d.name for d in base_dir.iterdir() if (d / "projet.pkl").is_file()),
        key=str.lower,
    )


class Student:
    def __init__(self, prenom, nom, photo=None):
        self.prenom = prenom
        self.nom = nom
        self.photo = photo  # nom du fichier photo associé, ou None

    def __eq__(self, other):
        return (
            isinstance(other, Student)
            and self.prenom == other.prenom
            and self.nom == other.nom
            and self.photo == other.photo
        )

    def __repr__(self):
        return f"Student({self.prenom!r}, {self.nom!r}, photo={self.photo!r})"


class TrombiProject:
    def __init__(self, nom):
        self.nom = nom
        self.students = []  # liste de Student
        self.photos = []  # liste de noms de fichiers photo
        self.crops = {}  # nom de photo -> cadre (x, y, largeur, hauteur) dans l'original
        self.alertes = {}  # nom de photo -> message (aucun visage, plusieurs visages...)
        # Réglages de l'export Word, retenus d'une fois sur l'autre.
        self.titre_export = ""  # vide = nom du trombinoscope
        self.nb_colonnes = 5

    def folder(self, base_dir=None):
        """Dossier du projet : trombi/<nom_du_trombi>/"""
        return Path(base_dir or TROMBI_DIR) / self.nom

    def save(self, base_dir=None):
        dossier = self.folder(base_dir)
        dossier.mkdir(parents=True, exist_ok=True)
        with open(dossier / "projet.pkl", "wb") as f:
            pickle.dump(self, f)

    @staticmethod
    def load(nom, base_dir=None):
        chemin = Path(base_dir or TROMBI_DIR) / nom / "projet.pkl"
        with open(chemin, "rb") as f:
            projet = pickle.load(f)
        return projet

    def __setstate__(self, state):
        """Appelé par pickle au chargement.

        Si un ancien fichier .pkl ne contient pas un attribut ajouté depuis,
        on part des valeurs par défaut de __init__ puis on écrase avec
        ce qui a été sauvegardé.
        """
        self.__init__(state.get("nom", ""))
        self.__dict__.update(state)

    def __eq__(self, other):
        return (
            isinstance(other, TrombiProject)
            and self.nom == other.nom
            and self.students == other.students
            and self.photos == other.photos
            and self.crops == other.crops
            and self.alertes == other.alertes
        )

    def retirer_photo(self, nom_photo):
        """Retire une photo du projet et la désassocie de son étudiant."""
        if nom_photo in self.photos:
            self.photos.remove(nom_photo)
        self.crops.pop(nom_photo, None)
        self.alertes.pop(nom_photo, None)
        for etudiant in self.students:
            if etudiant.photo == nom_photo:
                etudiant.photo = None
