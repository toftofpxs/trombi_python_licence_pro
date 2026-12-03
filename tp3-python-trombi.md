# TP3 — Python : réalisation et distribution d'un trombinoscope

**Niveau :** Licence Informatique
**Travail :** en binôme
**Durée indicative :** 2 séances de 4 h 
**Environnement :** Windows 10/11, Python ≥ 3.12, `uv`, PyQt6, Nuitka, Inno Setup 6
**Programmation assistée par IA :** autorisée (et attendue) — voir §3

---

## 1. Contexte

En début d'année, chaque enseignant reçoit un fichier Excel avec la liste des étudiants
d'une promotion et un dossier de photos plus ou moins bien cadrées. Fabriquer le
trombinoscope à la main (recadrer chaque photo, l'associer au bon nom, mettre en page
dans Word) prend des heures.

Vous allez développer une **application de bureau Windows** qui automatise ce travail,
puis la **compiler** et la **distribuer sous forme d'installateur** (`setup.exe`)
installable sur un poste qui n'a pas Python.

Le TP est découpé en **9 étapes**. À chaque étape, vous programmez **et** vous rédigez
la partie correspondante du **rapport**.

## 2. Objectifs pédagogiques

- Structurer une application Python de taille moyenne (séparation données / interface).
- Construire une interface graphique avec **PyQt6** (fenêtres, onglets, signaux/slots, dialogues).
- Manipuler des images (**Pillow**), détecter des visages (**OpenCV**), lire un Excel (**pandas**),
  générer un Word (**python-docx**), sérialiser des objets (**pickle**).
- Gérer un projet et ses dépendances avec **uv**.
- Compiler un programme Python avec **Nuitka** et produire un installateur **Inno Setup**.
- **Utiliser une IA de programmation de façon critique** : formuler une demande précise,
  relire et comprendre le code produit, le tester, le corriger, justifier les choix.

## 3. Règles d'utilisation de l'IA

Vous pouvez utiliser l'assistant de votre choix (Claude, ChatGPT, Copilot, Mistral…).
L'IA écrit une grande partie du code : **ce qui est évalué, c'est ce que vous avez compris.**

1. **Vous êtes responsables de chaque ligne rendue.** Vous devez pouvoir expliquer
   n'importe quelle fonction de votre programme lors de la soutenance.
2. **Avancez étape par étape.** Ne demandez pas « fais-moi tout le trombinoscope » :
   une demande par étape, que vous testez avant de passer à la suite.
3. **Tenez un journal** (cf. §4) : demandes importantes faites à l'IA, ce qui a marché,
   ce qui n'a pas marché, ce que vous avez corrigé vous-mêmes.
4. **Commitez avec Git à la fin de chaque étape** (`git commit -m "Étape 3 : import Excel"`).
   L'historique fait partie du rendu.
5. **Soutenance individuelle (10 min) :** l'enseignant choisit un morceau de votre code et vous
   demande de l'expliquer ou de le modifier en direct, **sans IA**.

## 4. Le rapport (rédigé en parallèle du code)

Le rapport n'est pas un mode d'emploi du programme : il doit montrer **ce que vous avez
compris**, **les questions que vous vous êtes posées** et **les choix techniques que vous avez faits**.

### Structure attendue (8 à 15 pages, PDF)

1. **Introduction** : le problème, ce que fait votre application, captures d'écran.
2. **Architecture** : schéma des modules / classes, rôle de chacun, circulation des données.
3. **Une section par étape** (étapes 1 à 8), avec toujours les 5 rubriques suivantes :

   | Rubrique | Contenu attendu |
   |---|---|
   | **Ce qu'on a demandé à l'IA** | 1 à 3 demandes représentatives (recopiées), et pourquoi formulées ainsi |
   | **Ce qu'on a compris** | explication *avec vos mots* du code produit : extrait commenté de 10–30 lignes |
   | **Problèmes et corrections** | bugs rencontrés, réponses de l'IA fausses ou inadaptées, comment vous les avez détectés et corrigés |
   | **Choix techniques** | alternatives envisagées, option retenue, justification |
   | **Réponses aux questions** | les questions « Pour le rapport » de l'étape |

4. **Bilan** : ce qui fonctionne / ne fonctionne pas, ce que vous feriez autrement.
5. **Regard critique sur l'IA** (1 page) : où vous a-t-elle fait gagner du temps ?
   Où vous a-t-elle induits en erreur ? Qu'avez-vous appris que vous n'auriez pas appris sans elle,
   et inversement ?
6. **Annexe — journal de bord** : tableau daté (date, étape, demande, résultat, temps passé).

> **Ce qui fait un bon rapport :** « L'IA a proposé `os.getcwd()` pour trouver le dossier
> `trombi`. Ça marchait dans VS Code mais pas en double-cliquant sur l'exe, car le répertoire
> courant dépend du lancement. On a remplacé par… »
> **Ce qui fait un mauvais rapport :** « On a demandé à l'IA de gérer les chemins et ça marche. »

---

## 5. Les étapes

Chaque étape indique : **objectif**, **à faire**, **validation** (ce qui doit fonctionner
avant de passer à la suite) et **pour le rapport**.

### Étape 0 — Mise en place (séance 1)

**À faire**
```powershell
winget install --id=astral-sh.uv -e        # ou : pip install uv
uv init trombi-app
cd trombi-app
git init
uv add pyqt6 pillow pandas openpyxl python-docx "opencv-python-headless<5"
uv add --dev nuitka
```
Créez un `main.py` qui ouvre une fenêtre PyQt6 vide.

**Validation** : `uv run main.py` affiche une fenêtre.

**Pour le rapport**
- Q0.1 À quoi servent `pyproject.toml` et `uv.lock` ? Lequel est écrit à la main, lequel est généré ?
- Q0.2 Pourquoi `opencv-python-headless` plutôt que `opencv-python` dans une application Qt ?
- Q0.3 Qu'est-ce qu'un environnement virtuel et où `uv` le crée-t-il ?

### Étape 1 — Le modèle de données (séance 1)

**Objectif** : représenter un trombinoscope en mémoire et le sauvegarder, **sans aucune interface**.

**À faire**
- Classes `Student` (prénom, nom, photo associée) et `TrombiProject` (nom, liste d'étudiants,
  liste de photos, informations de recadrage…).
- Méthodes `save()` / `load()` avec **pickle** dans `trombi/<nom_du_trombi>/projet.pkl`.
- Un petit script de test (ou `pytest`) qui crée un projet, le sauvegarde, le recharge et compare.

**Validation** : le test passe ; le fichier `.pkl` existe.

**Pour le rapport**
- Q1.1 Dessinez le diagramme de classes de votre modèle.
- Q1.2 Pourquoi séparer le modèle de l'interface ? Que gagne-t-on pour les tests ?
- Q1.3 pickle : avantages ? Que se passe-t-il si vous ajoutez un attribut à `TrombiProject`
  et rechargez un ancien fichier ? Comment avez-vous géré ce cas ?
- Q1.4 Pourquoi ne faut-il jamais ouvrir un fichier pickle d'origine inconnue ?
  Quelle alternative (JSON…) aurait-on pu choisir, et pourquoi ne l'avez-vous pas (ou l'avez-vous) fait ?

### Étape 2 — Fenêtre principale (séance 1)

**Objectif** : créer / ouvrir un trombinoscope.

**À faire**
- Liste des sous-dossiers de `trombi/`.
- Boutons **Nouveau** (saisie d'un nom) et **Ouvrir** (ou double-clic).
- L'ouverture affiche une fenêtre dédiée au trombinoscope, avec des **onglets** (vides pour l'instant).
- Sauvegarde à la fermeture de cette fenêtre.

**Validation** : on crée un trombi, on ferme le programme, on le relance : le trombi est toujours là.

**Pour le rapport**
- Q2.1 Expliquez le mécanisme **signal / slot** de Qt sur un exemple de votre code.
- Q2.2 Que se passe-t-il si l'utilisateur saisit un nom avec `/`, `:` ou `?` ? Qu'avez-vous prévu ?
- Q2.3 Comment la fenêtre du trombinoscope sait-elle qu'elle doit sauvegarder en se fermant
  (`closeEvent`) ? Pourquoi est-ce une redéfinition de méthode ?

### Étape 3 — Onglet « Étudiants » (séance 1)

**À faire**
- Import d'un fichier Excel ; détection automatique des colonnes « nom » et « prénom »
  (insensible à la casse et aux accents : `NOM`, `Prénom`, `prenom`…). Si non trouvées,
  l'utilisateur choisit les colonnes.
- Tableau des étudiants ; **ajouter**, **modifier**, **supprimer**.

**Validation** : import du fichier Excel fourni, modification d'un nom, persistance après redémarrage.

**Pour le rapport**
- Q3.1 Montrez et expliquez la fonction de détection des colonnes. Quels cas avez-vous testés
  (colonnes manquantes, cellules vides, doublons) ?
- Q3.2 Comment supprimer les accents d'une chaîne en Python (`unicodedata`) ? Expliquez la normalisation NFD.
- Q3.3 `QTableWidget` ou `QTableView` + modèle : lequel avez-vous utilisé et pourquoi ?

### Étape 4 — Import et recadrage automatique des photos (séance 2)

**À faire**
- Onglet « Photos » : liste des photos, boutons **Importer un dossier** et **Ajouter une photo**.
- À l'import : redressement EXIF, **détection du visage** (OpenCV, classifieur de Haar),
  **recadrage** autour du visage, **compression** (≈ 400 Ko max, JPEG).
- Conservation de l'**original** dans un sous-dossier (pour pouvoir recadrer plus tard).

**Validation** : import du dossier de test ; les photos sont recadrées sur les visages et pèsent moins de 400 Ko.

**Pour le rapport**
- Q4.1 Qu'est-ce qu'un classifieur de Haar ? Que représente le fichier
  `haarcascade_frontalface_default.xml` ? Que signifient `scaleFactor` et `minNeighbors` ?
- Q4.2 Expliquez **le calcul du cadre** : à partir du rectangle du visage, comment obtenez-vous
  un cadre plus large, au bon ratio, qui ne dépasse pas de l'image ? Faites un schéma.
- Q4.3 Que fait votre programme si aucun visage n'est détecté ? Si deux visages le sont ?
- Q4.4 Comment atteignez-vous la taille cible de 400 Ko ? (redimensionnement, qualité JPEG, boucle…)
- Q4.5 Pourquoi certaines photos de téléphone apparaissent-elles couchées ? (EXIF)
- Q4.6 Pourquoi conserver l'original ? Quel coût en espace disque ?

### Étape 5 — Recadrage manuel et affichages (séance 2)

**À faire**
- Un clic sur une photo l'affiche en grand ; un **éditeur** permet de déplacer / redimensionner
  le cadre à la souris ; le résultat est recalculé à partir de l'original.
- Bouton pour basculer entre **liste de fichiers** et **grille de vignettes**.

**Validation** : une photo mal recadrée automatiquement peut être corrigée à la main.

**Pour le rapport**
- Q5.1 L'image est affichée réduite à l'écran : comment convertissez-vous les coordonnées
  de la souris (widget) en coordonnées de l'image originale ?
- Q5.2 Quels événements Qt avez-vous redéfinis (`mousePressEvent`, `paintEvent`…) et dans quel ordre sont-ils appelés ?
- Q5.3 L'import de 40 photos fige-t-il l'interface ? Pourquoi ? Quelle solution (barre de progression,
  `QThread`, `processEvents`) avez-vous retenue ?

### Étape 6 — Onglet « Organisation » (séance 3)

**À faire**
- Grille photo + « Prénom NOM » en dessous.
- Association par défaut dans l'**ordre alphabétique**.
- **Glisser-déposer** pour échanger deux photos.
- Emplacements **vides** s'il y a moins de photos que d'étudiants.

**Validation** : on échange deux photos ; l'association est conservée après redémarrage.

**Pour le rapport**
- Q6.1 Comment l'association photo ↔ étudiant est-elle stockée dans le modèle ?
  Que se passe-t-il si on supprime un étudiant ou une photo ?
- Q6.2 Expliquez le fonctionnement du glisser-déposer dans Qt (`QDrag`, `QMimeData`, `dropEvent`).
- Q6.3 Tri alphabétique : comment avez-vous traité les accents et les majuscules (« Émilie » vs « Eric ») ?

### Étape 7 — Export Word (séance 3)

**À faire** : générer un `.docx` (titre, tableau de N colonnes paramétrable, photo + nom dans chaque case).

**Validation** : le document s'ouvre dans Word / LibreOffice et tient proprement sur les pages.

**Pour le rapport**
- Q7.1 Comment avez-vous calculé la taille des photos en fonction du nombre de colonnes et des marges ?
- Q7.2 Quelles limites de `python-docx` avez-vous rencontrées ?

### Étape 8 — Compilation Nuitka (séance 3)

**Le piège des chemins.** Une fois installé dans `C:\Program Files\...`, le programme
**n'a pas le droit d'écrire** dans son dossier, et le répertoire courant dépend de la façon
dont il est lancé. Il faut donc :
- fichiers fournis (haarcascade, icône) : à côté de l'exécutable → `Path(__file__).parent` ;
- données de l'utilisateur (`trombi/`) : dans ses Documents →
  `QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)`.

**À faire** : script `build/build_nuitka.py`. Point de départ :
```python
import subprocess, sys
subprocess.run([
    sys.executable, "-m", "nuitka",
    "--standalone",
    "--enable-plugin=pyqt6",
    "--windows-console-mode=disable",
    "--include-data-files=assets/haarcascade_frontalface_default.xml=haarcascade_frontalface_default.xml",
    "--output-dir=dist",
    "--output-filename=trombinoscope.exe",
    "main.py",
], check=True)
```
Un compilateur C est nécessaire (Visual Studio Build Tools, ou MinGW64 téléchargé
automatiquement par Nuitka). En cas de plantage silencieux, recompiler avec
`--windows-console-mode=force` pour voir les erreurs.

**Validation** : `dist\main.dist\trombinoscope.exe` fonctionne, lancé par double-clic.

**Pour le rapport**
- Q8.1 Que fait Nuitka, concrètement ? Différence avec PyInstaller ?
- Q8.2 `--standalone` vs `--onefile` : avantages et inconvénients ? Lequel avez-vous choisi ?
- Q8.3 Taille du dossier `main.dist` ? Quelles bibliothèques pèsent le plus ? Une piste pour réduire ?
- Q8.4 Pourquoi `--include-data-files` ? Quelles erreurs avez-vous eues avant de le mettre ?
- Q8.5 Montrez les modifications de chemins que vous avez dû faire, et pourquoi le programme
  marchait pourtant avec `uv run`.

### Étape 9 — Installateur Inno Setup (séance 3)

**À faire** : script `build/installer.iss` (l'assistant *File → New* d'Inno Setup donne une base),
qui installe le contenu de `dist\main.dist\`, crée un raccourci dans le menu Démarrer
(et optionnellement sur le bureau), en français, avec une icône.
```powershell
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" build\installer.iss
```

**Validation (obligatoire)** : sur un poste ou une VM **sans Python** : installer, créer un
trombinoscope complet, exporter le Word, puis **désinstaller**.

**Pour le rapport**
- Q9.1 Expliquez les sections `[Setup]`, `[Files]`, `[Icons]`, `[Run]` de votre script.
- Q9.2 À quoi sert `AppId` ? Que se passe-t-il si deux logiciels ont le même ?
- Q9.3 Que signifient `{autopf}`, `{app}`, `{autodesktop}` ? Que change `PrivilegesRequired=lowest` ?
- Q9.4 Les trombinoscopes de l'utilisateur sont-ils supprimés à la désinstallation ? Est-ce souhaitable ?

---

## 6. Données de test et RGPD

Un jeu de test (dossier de photos + fichier Excel) est fourni sur l'ENT. Utilisez **uniquement**
ces données ou des photos libres de droits : pas de photos réelles de vos camarades sans leur accord.
Ne transmettez pas de données personnelles réelles à un service d'IA en ligne.

## 7. Rendu

Une archive `TP3_NOM1_NOM2.zip` déposée sur l'ENT contenant :

- le dépôt Git complet (dossier `.git` inclus, sans `.venv/`, `dist/`, `__pycache__/`) ;
- `build/build_nuitka.py` et `build/installer.iss` ;
- `trombinoscope_setup_x.y.z.exe` (ou un lien de téléchargement s'il est trop lourd) ;
- un `README.md` : lancement depuis les sources, procédure de compilation ;
- le **rapport** en PDF (§4), avec le journal de bord en annexe.

## 8. Barème indicatif (/20)

| Critère | Points |
|---|---|
| **Programme** — fonctionnalités des étapes 1 à 7 | 6 |
| **Distribution** — exécutable Nuitka et installateur testés sur poste sans Python | 3 |
| **Rapport** — compréhension du code (extraits expliqués, schémas) | 3 |
| **Rapport** — choix techniques justifiés, problèmes rencontrés et corrections | 2 |
| **Rapport** — réponses aux questions des étapes | 2 |
| **Rapport** — regard critique sur l'IA + journal de bord | 1 |
| **Soutenance** — explication / modification du code sans IA | 3 |

> Un programme qui fonctionne mais que le binôme ne sait pas expliquer en soutenance
> sera fortement pénalisé.

## 9. Bonus (jusqu'à +2)

- Choix du format des photos (carré, 3:4, identité 35×45 mm) pour tout le trombinoscope.
- Bouton « revenir à la photo d'origine ».
- Export PDF.
- Tests unitaires `pytest` (modèle, détection des colonnes, calcul du cadre).
- Version affichée dans un menu « À propos », lue depuis `pyproject.toml` et reprise dans l'installateur.
