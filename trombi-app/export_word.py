"""Export du trombinoscope en document Word (aucune dépendance à l'interface)."""

import io
import math
from dataclasses import dataclass
from datetime import date

from docx import Document
from docx.enum.table import WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

from organisation import etudiants_tries
from photos import RATIO, chemin_recadree

# Page A4 portrait, en cm.
LARGEUR_PAGE, HAUTEUR_PAGE = 21.0, 29.7
MARGE_PAGE = 1.5
MARGE_CELLULE = 0.2  # marge intérieure gauche et droite de chaque case
HAUTEUR_TITRE = 2.0  # titre + sous-titre, sur la 1re page (estimation)
ESPACE_LIGNE = 0.4  # espace vertical en plus dans chaque case
CM_PAR_POINT = 2.54 / 72  # 1 point typographique = 1/72 de pouce
RESOLUTION = 300  # points par pouce : qualité d'impression


@dataclass
class MiseEnPage:
    largeur_colonne: float  # cm
    largeur_photo: float  # cm
    hauteur_photo: float  # cm
    taille_police: int  # points
    hauteur_case: float  # cm
    lignes_par_page: int


def taille_police(nb_colonnes):
    """Plus il y a de colonnes, plus les cases sont étroites : on réduit le texte."""
    if nb_colonnes <= 3:
        return 11
    if nb_colonnes <= 5:
        return 10
    if nb_colonnes <= 7:
        return 9
    return 8


def calculer_mise_en_page(nb_colonnes):
    """Taille des photos en fonction du nombre de colonnes et des marges (Q7.1).

    largeur utile  = largeur de la page - 2 marges
    colonne        = largeur utile / nb de colonnes
    photo          = colonne - 2 marges de cellule ; hauteur = largeur / ratio
    Avec peu de colonnes, la photo serait plus haute que la page : on limite
    alors sa hauteur à ce qui tient sous le titre, et on recalcule sa largeur.
    """
    if nb_colonnes < 1:
        raise ValueError("Il faut au moins une colonne.")
    largeur_utile = LARGEUR_PAGE - 2 * MARGE_PAGE
    hauteur_utile = HAUTEUR_PAGE - 2 * MARGE_PAGE

    largeur_colonne = largeur_utile / nb_colonnes
    largeur_photo = largeur_colonne - 2 * MARGE_CELLULE
    hauteur_photo = largeur_photo / RATIO

    police = taille_police(nb_colonnes)
    hauteur_nom = 2 * police * 1.2 * CM_PAR_POINT  # 2 lignes, interligne 1,2
    hauteur_max = hauteur_utile - HAUTEUR_TITRE - hauteur_nom - ESPACE_LIGNE
    if hauteur_photo > hauteur_max:
        hauteur_photo = hauteur_max
        largeur_photo = hauteur_photo * RATIO

    hauteur_case = hauteur_photo + hauteur_nom + ESPACE_LIGNE
    lignes_par_page = max(1, math.floor((hauteur_utile - HAUTEUR_TITRE) / hauteur_case))
    return MiseEnPage(largeur_colonne, largeur_photo, hauteur_photo, police,
                      hauteur_case, lignes_par_page)


def image_pour_word(chemin, largeur_cm):
    """Photo réduite à la résolution d'impression : une photo de 3 cm n'a pas
    besoin de 900 px de large. Le .docx est ainsi ~5 fois plus léger."""
    largeur_px = round(largeur_cm / 2.54 * RESOLUTION)
    with Image.open(chemin) as image:
        image = image.convert("RGB")
        if image.width > largeur_px:
            hauteur_px = round(image.height * largeur_px / image.width)
            image = image.resize((largeur_px, hauteur_px), Image.Resampling.LANCZOS)
        tampon = io.BytesIO()
        image.save(tampon, "JPEG", quality=85)
    tampon.seek(0)
    return tampon


def ligne_insecable(ligne):
    """Empêche Word de couper une ligne du tableau entre deux pages.
    python-docx n'a pas de propriété pour ça : on ajoute l'élément XML
    <w:cantSplit/> nous-mêmes dans les propriétés de la ligne (<w:trPr>)."""
    proprietes = ligne._tr.get_or_add_trPr()
    proprietes.append(OxmlElement("w:cantSplit"))


def paragraphe_compact(paragraphe):
    format_ = paragraphe.paragraph_format
    format_.space_before = Pt(0)
    format_.space_after = Pt(0)
    format_.alignment = WD_ALIGN_PARAGRAPH.CENTER


def exporter_word(projet, chemin_sortie, nb_colonnes=5, titre=None, inclure_sans_photo=True):
    """Crée le .docx. Renvoie le nombre d'étudiants placés dans le document."""
    etudiants = etudiants_tries(projet)
    if not inclure_sans_photo:
        etudiants = [e for e in etudiants if e.photo]
    if not etudiants:
        raise ValueError("Aucun étudiant à exporter.")

    mise_en_page = calculer_mise_en_page(nb_colonnes)
    document = Document()

    section = document.sections[0]
    section.page_width, section.page_height = Cm(LARGEUR_PAGE), Cm(HAUTEUR_PAGE)
    for cote in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(section, cote, Cm(MARGE_PAGE))

    # Titre et sous-titre
    titre_doc = document.add_heading(titre or projet.nom, level=1)
    titre_doc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sous_titre = document.add_paragraph(
        f"{len(etudiants)} étudiant(s) — {date.today().strftime('%d/%m/%Y')}")
    sous_titre.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Tableau
    nb_lignes = math.ceil(len(etudiants) / nb_colonnes)
    tableau = document.add_table(rows=nb_lignes, cols=nb_colonnes)
    tableau.alignment = WD_TABLE_ALIGNMENT.CENTER
    tableau.autofit = False  # largeurs fixes, sinon Word les recalcule selon le contenu
    largeur = Cm(mise_en_page.largeur_colonne)
    # Word lit la largeur des colonnes, LibreOffice celle des cellules : on règle les deux.
    for colonne in tableau.columns:
        colonne.width = largeur
    for ligne in tableau.rows:
        ligne_insecable(ligne)
        # Même hauteur pour toutes les lignes, même sans photo : grille régulière,
        # et le nombre de lignes par page calculé plus haut devient exact.
        ligne.height = Cm(mise_en_page.hauteur_case)
        ligne.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
        for cellule in ligne.cells:
            cellule.width = largeur

    for rang, etudiant in enumerate(etudiants):
        cellule = tableau.cell(*divmod(rang, nb_colonnes))
        para_photo = cellule.paragraphs[0]
        paragraphe_compact(para_photo)
        para_photo.paragraph_format.space_before = Pt(4)

        chemin = chemin_recadree(projet.folder(), etudiant.photo) if etudiant.photo else None
        if chemin and chemin.exists():
            para_photo.add_run().add_picture(
                image_pour_word(chemin, mise_en_page.largeur_photo),
                width=Cm(mise_en_page.largeur_photo))
        else:
            vide = para_photo.add_run("(photo manquante)")
            vide.italic = True
            vide.font.size = Pt(mise_en_page.taille_police - 1)
            vide.font.color.rgb = RGBColor(0x99, 0x99, 0x99)

        para_nom = cellule.add_paragraph()
        paragraphe_compact(para_nom)
        para_nom.paragraph_format.space_after = Pt(6)
        prenom = para_nom.add_run(etudiant.prenom + " ")
        nom = para_nom.add_run(etudiant.nom.upper())
        nom.bold = True
        for morceau in (prenom, nom):
            morceau.font.size = Pt(mise_en_page.taille_police)

    document.save(chemin_sortie)
    return len(etudiants)
