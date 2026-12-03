"""Traitement des photos : redressement EXIF, détection du visage, recadrage,
compression. Aucune dépendance à l'interface."""

import io
import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

# Fichier FOURNI avec l'application : à côté du programme (Path(__file__),
# pas os.getcwd()). Nuitka le copie dans main.dist/assets/ (--include-data-dir).
HAARCASCADE = Path(__file__).parent / "assets" / "haarcascade_frontalface_default.xml"

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}

RATIO = 3 / 4  # largeur / hauteur du cadre (format portrait)
TAILLE_MAX_OCTETS = 400 * 1024  # 400 Ko
DIMENSIONS_MAX = (900, 1200)  # largement suffisant pour une photo de trombinoscope
COTE_DETECTION = 1000  # on détecte sur une copie réduite : bien plus rapide

DOSSIER_ORIGINAUX = "originaux"
DOSSIER_PHOTOS = "photos"

_classifieur = None


def classifieur():
    """Charge le classifieur de Haar une seule fois (le chargement est lent)."""
    global _classifieur
    if _classifieur is None:
        _classifieur = cv2.CascadeClassifier(str(HAARCASCADE))
        if _classifieur.empty():
            raise FileNotFoundError(f"Classifieur introuvable : {HAARCASCADE}")
    return _classifieur


def est_une_image(chemin):
    return Path(chemin).suffix.lower() in EXTENSIONS


def charger_image(chemin):
    """Ouvre l'image, la redresse selon son orientation EXIF, et la met en RVB.

    Un téléphone enregistre souvent les pixels « couchés » et ajoute dans l'EXIF
    une étiquette Orientation qui dit comment tourner l'image à l'affichage.
    exif_transpose applique cette rotation pour de bon.
    """
    with Image.open(chemin) as image:
        image = ImageOps.exif_transpose(image)
        return image.convert("RGB")  # PNG avec transparence, niveaux de gris... -> RVB


def detecter_visages(image):
    """Renvoie la liste des visages (x, y, largeur, hauteur) en coordonnées de `image`."""
    echelle = min(1.0, COTE_DETECTION / max(image.size))
    petite = image.resize((round(image.width * echelle), round(image.height * echelle)))
    gris = cv2.cvtColor(np.array(petite), cv2.COLOR_RGB2GRAY)
    gris = cv2.equalizeHist(gris)  # améliore le contraste (photos sombres)

    visages = classifieur().detectMultiScale(
        gris,
        scaleFactor=1.1,  # on réduit l'image de 10 % entre deux passages
        minNeighbors=5,  # nb de détections voisines exigées pour valider un visage
        minSize=(int(min(petite.size) * 0.08),) * 2,  # ignore les visages minuscules
    )
    # Retour aux coordonnées de l'image complète.
    return [tuple(round(v / echelle) for v in visage) for visage in visages]


def ajuster_cadre(x, y, largeur, hauteur, largeur_image, hauteur_image):
    """Fait tenir un cadre dans l'image sans changer son ratio.

    1. S'il est plus grand que l'image, on le réduit (autour de son centre).
    2. S'il dépasse d'un côté, on le décale vers l'intérieur.
    """
    echelle = min(1.0, largeur_image / largeur, hauteur_image / hauteur)
    if echelle < 1:
        cx, cy = x + largeur / 2, y + hauteur / 2
        largeur, hauteur = largeur * echelle, hauteur * echelle
        x, y = cx - largeur / 2, cy - hauteur / 2

    largeur, hauteur = round(largeur), round(hauteur)
    x = min(max(round(x), 0), largeur_image - largeur)
    y = min(max(round(y), 0), hauteur_image - hauteur)
    return x, y, largeur, hauteur


def calculer_cadre(visage, taille_image, ratio=RATIO):
    """Cadre portrait autour d'un visage (x, y, l, h) détecté par Haar.

    Le rectangle de Haar couvre à peu près des sourcils au menton : on prend
    un cadre 2,6 fois plus haut (cheveux + cou + haut des épaules), au bon
    ratio, avec le centre du visage à 45 % de la hauteur en partant du haut.
    """
    fx, fy, fl, fh = visage
    hauteur = fh * 2.6
    largeur = hauteur * ratio
    centre_x = fx + fl / 2
    centre_y = fy + fh / 2
    x = centre_x - largeur / 2
    y = centre_y - 0.45 * hauteur
    return ajuster_cadre(x, y, largeur, hauteur, *taille_image)


def cadre_par_defaut(taille_image, ratio=RATIO):
    """Sans visage : le plus grand cadre au bon ratio, centré horizontalement,
    placé dans le haut de l'image (c'est là qu'est la tête en général)."""
    largeur_image, hauteur_image = taille_image
    hauteur = min(hauteur_image, largeur_image / ratio)
    largeur = hauteur * ratio
    x = (largeur_image - largeur) / 2
    y = (hauteur_image - hauteur) / 3
    return ajuster_cadre(x, y, largeur, hauteur, largeur_image, hauteur_image)


def deplacer_cadre(cadre, dx, dy, taille_image):
    """Translate le cadre de (dx, dy) sans le faire sortir de l'image."""
    x, y, largeur, hauteur = cadre
    return ajuster_cadre(x + dx, y + dy, largeur, hauteur, *taille_image)


def redimensionner_cadre(cadre, coin, point, taille_image, ratio=RATIO, largeur_min=60):
    """Redimensionne le cadre en tirant le coin `coin` ('hg', 'hd', 'bg', 'bd')
    jusqu'au point `point` (coordonnées de l'image).

    Le coin opposé (l'« ancre ») reste fixe et le ratio est conservé :
    la souris donne une largeur et une hauteur souhaitées, on garde la plus
    grande des deux (convertie au ratio), puis on la limite à la place
    disponible entre l'ancre et le bord de l'image.
    """
    x, y, largeur, hauteur = cadre
    largeur_image, hauteur_image = taille_image
    gauche = coin in ("hg", "bg")  # le coin tiré est-il à gauche ?
    haut = coin in ("hg", "hd")  # ... en haut ?
    ancre_x = x + largeur if gauche else x
    ancre_y = y + hauteur if haut else y
    px, py = point

    voulue_l = (ancre_x - px) if gauche else (px - ancre_x)
    voulue_h = (ancre_y - py) if haut else (py - ancre_y)
    largeur = max(voulue_l, voulue_h * ratio, largeur_min)

    place_l = ancre_x if gauche else largeur_image - ancre_x
    place_h = ancre_y if haut else hauteur_image - ancre_y
    largeur = min(largeur, place_l, place_h * ratio)
    hauteur = largeur / ratio

    x = ancre_x - largeur if gauche else ancre_x
    y = ancre_y - hauteur if haut else ancre_y
    return ajuster_cadre(x, y, largeur, hauteur, largeur_image, hauteur_image)


def cadre_automatique(image):
    """Détecte le visage et renvoie (cadre, alerte) ; alerte vaut None si un seul visage."""
    visages = detecter_visages(image)
    if not visages:
        return cadre_par_defaut(image.size), "Aucun visage détecté : cadrage centré par défaut."
    # Plusieurs visages : on garde le plus grand (le plus proche de l'objectif).
    visage = max(visages, key=lambda v: v[2] * v[3])
    alerte = None if len(visages) == 1 else (
        f"{len(visages)} visages détectés : le plus grand a été choisi.")
    return calculer_cadre(visage, image.size), alerte


def recadrer(image, cadre):
    x, y, largeur, hauteur = cadre
    return image.crop((x, y, x + largeur, y + hauteur))


def compresser(image, taille_max=TAILLE_MAX_OCTETS):
    """Renvoie les octets d'un JPEG de moins de `taille_max`.

    1. On réduit d'abord les dimensions (inutile de garder 6000 px de haut).
    2. On baisse la qualité JPEG de 90 à 50 jusqu'à passer sous la limite.
    3. Si ça ne suffit pas, on réduit encore les dimensions de 20 % et on recommence.
    """
    image = image.copy()
    image.thumbnail(DIMENSIONS_MAX, Image.Resampling.LANCZOS)  # garde le ratio
    while True:
        for qualite in range(90, 45, -10):
            tampon = io.BytesIO()
            image.save(tampon, "JPEG", quality=qualite, optimize=True)
            if tampon.tell() <= taille_max:
                return tampon.getvalue()
        image = image.resize((int(image.width * 0.8), int(image.height * 0.8)),
                             Image.Resampling.LANCZOS)


def chemin_original(dossier_projet, nom_photo):
    return Path(dossier_projet) / DOSSIER_ORIGINAUX / nom_photo


def chemin_recadree(dossier_projet, nom_photo):
    """La photo recadrée est toujours un JPEG : 'a.png' -> photos/a.jpg."""
    return Path(dossier_projet) / DOSSIER_PHOTOS / (Path(nom_photo).stem + ".jpg")


def nom_disponible(dossier_projet, nom):
    """'a.jpg' -> 'a_2.jpg' si 'a.jpg' est déjà pris dans originaux/ ou photos/."""
    base, extension = Path(nom).stem, Path(nom).suffix
    numero = 2
    while (chemin_original(dossier_projet, nom).exists()
           or chemin_recadree(dossier_projet, nom).exists()):
        nom = f"{base}_{numero}{extension}"
        numero += 1
    return nom


def generer_photo(dossier_projet, nom_photo, cadre):
    """(Re)fabrique la photo recadrée à partir de l'original et du cadre.
    Servira au recadrage manuel de l'étape 5."""
    image = charger_image(chemin_original(dossier_projet, nom_photo))
    chemin_recadree(dossier_projet, nom_photo).write_bytes(compresser(recadrer(image, cadre)))


def importer_photo(source, dossier_projet):
    """Importe une photo dans le projet.

    - copie l'original tel quel dans originaux/ ;
    - détecte le visage et calcule le cadre ;
    - écrit la photo recadrée et compressée dans photos/.

    Renvoie (nom_photo, cadre, alerte) ; alerte vaut None si tout s'est bien passé,
    sinon un message à montrer à l'utilisateur.
    """
    source = Path(source)
    dossier_projet = Path(dossier_projet)
    (dossier_projet / DOSSIER_ORIGINAUX).mkdir(parents=True, exist_ok=True)
    (dossier_projet / DOSSIER_PHOTOS).mkdir(parents=True, exist_ok=True)

    nom = nom_disponible(dossier_projet, source.name)
    image = charger_image(source)  # échoue ici si le fichier n'est pas une image
    shutil.copy2(source, chemin_original(dossier_projet, nom))

    cadre, alerte = cadre_automatique(image)
    chemin_recadree(dossier_projet, nom).write_bytes(compresser(recadrer(image, cadre)))
    return nom, cadre, alerte


def supprimer_photo(dossier_projet, nom_photo):
    """Efface l'original et la photo recadrée (sans erreur s'ils n'existent plus)."""
    chemin_original(dossier_projet, nom_photo).unlink(missing_ok=True)
    chemin_recadree(dossier_projet, nom_photo).unlink(missing_ok=True)
