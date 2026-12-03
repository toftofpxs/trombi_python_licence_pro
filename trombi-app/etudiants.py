"""Import d'une liste d'étudiants depuis Excel (aucune dépendance à l'interface)."""

import unicodedata

import pandas as pd

from model import Student

# En-têtes reconnus, une fois normalisés (minuscules, sans accents, sans espaces).
SYNONYMES_PRENOM = {"prenom", "prenoms", "firstname", "givenname"}
SYNONYMES_NOM = {"nom", "noms", "nomdefamille", "nomdenaissance", "lastname",
                 "surname", "familyname"}


def normaliser(texte):
    """'  Prénom(s) ' -> 'prenoms' : minuscules, sans accents, lettres et chiffres seulement.

    NFD décompose 'é' en 'e' + accent aigu combinant ; les accents combinants
    sont de catégorie Unicode 'Mn' (Mark, nonspacing) et sont retirés.
    """
    decompose = unicodedata.normalize("NFD", str(texte))
    sans_accents = "".join(c for c in decompose if unicodedata.category(c) != "Mn")
    return "".join(c for c in sans_accents.lower() if c.isalnum())


def detecter_colonnes(entetes):
    """Cherche les colonnes prénom et nom dans une ligne d'en-têtes.

    Renvoie (indice_prenom, indice_nom) ; un indice vaut None si non trouvé.
    On travaille avec des indices (et pas des noms) car deux colonnes
    peuvent porter le même titre.
    """
    normes = [normaliser(e) for e in entetes]

    def chercher(synonymes, est_candidat, exclu=None):
        # 1er passage : correspondance exacte ; 2e passage : correspondance approchée.
        for i, n in enumerate(normes):
            if n in synonymes and i != exclu:
                return i
        for i, n in enumerate(normes):
            if est_candidat(n) and i != exclu:
                return i
        return None

    i_prenom = chercher(SYNONYMES_PRENOM, lambda n: n.startswith("prenom"))
    # "nometprenom" commence par "nom" mais n'est pas une colonne nom seule.
    i_nom = chercher(SYNONYMES_NOM,
                     lambda n: n.startswith("nom") and "prenom" not in n,
                     exclu=i_prenom)
    return i_prenom, i_nom


def lire_excel(chemin, lignes_max_entete=10):
    """Lit la première feuille du fichier.

    Renvoie (entetes, lignes) : la ligne d'en-têtes et les lignes de données,
    toutes sous forme de listes de chaînes (cellule vide -> "").
    La ligne d'en-têtes n'est pas forcément la première (titre au-dessus) :
    on prend la première ligne, parmi les 10 premières, où l'on reconnaît
    à la fois prénom et nom ; à défaut, la première ligne non vide.
    """
    df = pd.read_excel(chemin, header=None, dtype=str, keep_default_na=False)
    lignes = [[str(v).strip() for v in ligne] for ligne in df.itertuples(index=False)]

    for i, ligne in enumerate(lignes[:lignes_max_entete]):
        if None not in detecter_colonnes(ligne):
            return ligne, lignes[i + 1:]
    for i, ligne in enumerate(lignes):
        if any(ligne):
            return ligne, lignes[i + 1:]
    return [], []


def cle(prenom, nom):
    """Clé de comparaison pour repérer les doublons ('Émilie DURAND' == 'emilie durand')."""
    return normaliser(prenom), normaliser(nom)


def extraire_etudiants(lignes, i_prenom, i_nom, existants=()):
    """Construit les Student à partir des lignes de données.

    Renvoie (etudiants, nb_lignes_vides, doublons) :
    - les lignes où prénom ET nom sont vides sont ignorées ;
    - un étudiant déjà présent (dans `existants` ou plus haut dans le fichier)
      n'est pas ajouté une 2e fois ; son nom est ajouté à `doublons`.
    """
    deja_vus = {cle(s.prenom, s.nom) for s in existants}
    etudiants, nb_vides, doublons = [], 0, []
    for ligne in lignes:
        prenom = ligne[i_prenom].strip()
        nom = ligne[i_nom].strip()
        if not prenom and not nom:
            nb_vides += 1
            continue
        k = cle(prenom, nom)
        if k in deja_vus:
            doublons.append(f"{prenom} {nom}")
            continue
        deja_vus.add(k)
        etudiants.append(Student(prenom, nom))
    return etudiants, nb_vides, doublons


def lettre_colonne(indice):
    """0 -> 'A', 25 -> 'Z', 26 -> 'AA' (comme dans Excel)."""
    lettres = ""
    indice += 1
    while indice:
        indice, reste = divmod(indice - 1, 26)
        lettres = chr(ord("A") + reste) + lettres
    return lettres
