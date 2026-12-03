"""Compile l'application avec Nuitka.

Usage (depuis le dossier trombi-app) :
    uv run python build/build_nuitka.py            # version normale, sans console
    uv run python build/build_nuitka.py --console  # avec console, pour voir les erreurs

Résultat : dist/main.dist/trombinoscope.exe (+ les DLL et fichiers à côté).
"""

import argparse
import os
import subprocess
import sys
import tomllib
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent  # dossier trombi-app


def version_du_projet():
    """La version est écrite à un seul endroit : pyproject.toml."""
    with open(RACINE / "pyproject.toml", "rb") as f:
        return tomllib.load(f)["project"]["version"]


def msvc_installe():
    """Visual Studio (ou ses Build Tools) avec le compilateur C++ est-il installé ?"""
    vswhere = Path(r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe")
    if not vswhere.exists():
        return False
    resultat = subprocess.run(
        [vswhere, "-products", "*", "-requires",
         "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"],
        capture_output=True, text=True)
    return bool(resultat.stdout.strip())


def environnement_avec_zig():
    """Nuitka cherche « zig » dans le PATH mais ne le télécharge pas : on lui
    donne celui du paquet Python ziglang (dépendance de développement)."""
    env = os.environ.copy()
    try:
        import ziglang
    except ImportError:
        return env  # pas de ziglang : Nuitka cherchera zig ailleurs dans le PATH
    env["PATH"] = str(Path(ziglang.__file__).parent) + os.pathsep + env["PATH"]
    return env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--console", action="store_true",
                        help="garde une console ouverte pour lire les erreurs")
    args = parser.parse_args()

    version = version_du_projet()
    # Nuitka utilise MSVC s'il le trouve. Sinon : MinGW64 ne marche que jusqu'à
    # Python 3.12, donc avec Python 3.13 on demande Zig (téléchargé par Nuitka).
    compilateur = [] if msvc_installe() else ["--zig"]
    commande = [
        sys.executable, "-m", "nuitka",
        "--standalone",  # un dossier avec l'exe et tout ce qu'il faut (pas besoin de Python)
        "--enable-plugin=pyqt6",  # copie les DLL et plugins Qt nécessaires
        f"--windows-console-mode={'force' if args.console else 'disable'}",
        # Fichiers fournis : assets/ est recopié tel quel à côté de l'exe, ce qui
        # garde le même chemin relatif qu'avec « uv run » (Path(__file__).parent / "assets").
        "--include-data-dir=assets=assets",
        "--windows-icon-from-ico=assets/icone.ico",
        # Informations visibles dans Propriétés > Détails de l'exe.
        "--company-name=LP EVRY",
        "--product-name=Trombinoscope",
        f"--product-version={version}",
        f"--file-version={version}",
        "--file-description=Création de trombinoscopes",
        # Modules inutiles à l'application, que Nuitka suivrait sinon.
        "--nofollow-import-to=pytest,tkinter,IPython,matplotlib",
        "--assume-yes-for-downloads",  # accepte le téléchargement du compilateur C si besoin
        "--output-dir=dist",
        "--output-filename=trombinoscope.exe",
        *compilateur,
        "main.py",
    ]
    print("Compilation de la version", version, "avec", "Zig" if compilateur else "MSVC")
    subprocess.run(commande, check=True, cwd=RACINE, env=environnement_avec_zig())
    print("Terminé :", RACINE / "dist" / "main.dist" / "trombinoscope.exe")


if __name__ == "__main__":
    main()
