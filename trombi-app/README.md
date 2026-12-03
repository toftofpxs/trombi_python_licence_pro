# Trombinoscope

Application de bureau Windows (PyQt6) qui fabrique un trombinoscope à partir
d'une liste d'étudiants (Excel) et d'un dossier de photos : recadrage automatique
sur les visages, association photo ↔ étudiant, export Word.

TP3 Python — Licence professionnelle.

## Lancer depuis les sources

Prérequis : Windows 10/11 et [uv](https://docs.astral.sh/uv/)
(`winget install --id=astral-sh.uv -e`). uv installe lui-même Python si besoin.

```powershell
cd trombi-app
uv sync                 # crée .venv et installe les dépendances (uv.lock)
uv run main.py          # lance l'application
uv run pytest           # lance les tests
```

Les trombinoscopes sont enregistrés dans `Documents\Trombinoscopes\<nom>\` :
`projet.pkl` (le projet), `originaux\` (photos importées, intactes) et
`photos\` (photos recadrées et compressées).

Pour essayer : `tests\data\etudiants_exemple.xlsx` (noms fictifs) et le dossier
`images\` (photos libres de droits, Unsplash).

## Compiler (Nuitka)

Il faut un compilateur C. Le script utilise Visual Studio Build Tools s'il est
installé (charge de travail « Développement Desktop en C++ »), sinon Zig, fourni
par le paquet `ziglang` des dépendances de développement (`uv sync` l'installe).
MinGW64 ne convient pas : Nuitka ne l'accepte que jusqu'à Python 3.12.

```powershell
uv run python build/build_nuitka.py             # résultat : dist\main.dist\trombinoscope.exe
uv run python build/build_nuitka.py --console   # idem, avec une console pour lire les erreurs
```

Le dossier `dist\main.dist\` contient tout ce qu'il faut pour lancer
l'application sur un poste sans Python.

## Fabriquer l'installateur (Inno Setup)

Après la compilation, avec [Inno Setup 6](https://jrsoftware.org/isdl.php) :

```powershell
# Inno Setup installé pour l'utilisateur seul (winget install JRSoftware.InnoSetup) :
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" build\installer.iss
# Inno Setup installé pour tous :
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" build\installer.iss
```

Résultat : `dist\trombinoscope_setup_<version>.exe`. La version est celle de
`pyproject.toml` (Nuitka la recopie dans l'exe, Inno Setup la relit).

## Organisation du code

| Fichier | Rôle |
|---|---|
| `main.py` | point d'entrée, fenêtre principale (liste des trombinoscopes), chemins |
| `model.py` | `Student`, `TrombiProject`, sauvegarde pickle |
| `etudiants.py` | import Excel, détection des colonnes nom / prénom |
| `photos.py` | EXIF, détection des visages (Haar), calcul du cadre, compression |
| `organisation.py` | tri alphabétique, association photos ↔ étudiants |
| `export_word.py` | génération du document Word |
| `trombi_window.py` | fenêtre d'un trombinoscope et ses onglets |
| `onglet_*.py`, `editeur_cadre.py`, `vignettes.py` | interface des onglets |
| `assets/` | fichiers fournis : classifieur de Haar, icône |
| `build/` | scripts de compilation et d'installation |
| `tests/` | tests pytest |

Les modules sans interface (`model`, `etudiants`, `photos`, `organisation`,
`export_word`) n'importent pas PyQt6 et sont testés directement.
