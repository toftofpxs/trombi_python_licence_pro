"""Association photos <-> étudiants (aucune dépendance à l'interface).

L'association est stockée à un seul endroit : l'attribut `photo` de chaque
Student (nom du fichier, ou None). Les photos « libres » ne sont pas stockées,
on les recalcule : ce sont celles du projet qu'aucun étudiant n'utilise.
"""

import unicodedata


def cle_tri(texte):
    """Clé de tri « à la française » : sans accents, sans majuscules.

    sorted(["Eric", "Émilie", "emma"]) donne ['Eric', 'emma', 'Émilie'] car Python
    compare les codes Unicode ('E' = 69 < 'e' = 101 < 'É' = 201).
    Avec cette clé : 'emilie' < 'emma' < 'eric', l'ordre attendu.
    """
    decompose = unicodedata.normalize("NFD", texte)
    return "".join(c for c in decompose if unicodedata.category(c) != "Mn").casefold()


def cle_etudiant(etudiant):
    """Tri par nom puis prénom ; le texte exact départage (stable et déterministe)."""
    return (cle_tri(etudiant.nom), cle_tri(etudiant.prenom), etudiant.nom, etudiant.prenom)


def etudiants_tries(projet):
    return sorted(projet.students, key=cle_etudiant)


def photos_libres(projet):
    """Photos du projet qu'aucun étudiant n'utilise, par ordre alphabétique."""
    utilisees = {e.photo for e in projet.students}
    return sorted((p for p in projet.photos if p not in utilisees), key=cle_tri)


def nettoyer(projet):
    """Répare les associations invalides (photo supprimée, photo en double)."""
    existantes = set(projet.photos)
    deja_prises = set()
    for etudiant in etudiants_tries(projet):
        if etudiant.photo not in existantes or etudiant.photo in deja_prises:
            etudiant.photo = None
        else:
            deja_prises.add(etudiant.photo)


def completer(projet):
    """Donne les photos libres aux étudiants sans photo, dans l'ordre alphabétique
    (1er étudiant sans photo <- 1re photo libre, etc.). Ne touche pas aux
    associations existantes (celles que l'utilisateur a choisies)."""
    nettoyer(projet)
    libres = photos_libres(projet)
    for etudiant in etudiants_tries(projet):
        if not libres:
            break
        if etudiant.photo is None:
            etudiant.photo = libres.pop(0)


def associer_par_ordre_alphabetique(projet):
    """Refait toute l'association : i-ème étudiant <-> i-ème photo."""
    for etudiant in projet.students:
        etudiant.photo = None
    completer(projet)


def echanger(etudiant, autre):
    """Échange les photos de deux étudiants (l'une peut être None : case vide)."""
    etudiant.photo, autre.photo = autre.photo, etudiant.photo


def echanger_avec_photo_libre(etudiant, photo_libre):
    """L'étudiant prend la photo libre ; son ancienne photo devient libre."""
    etudiant.photo = photo_libre
