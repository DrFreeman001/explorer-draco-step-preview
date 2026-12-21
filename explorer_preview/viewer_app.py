"""Draco Viewer : un processus par fenêtre, sans inscription Shell."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading

import numpy as np
from PySide6.QtCore import Qt, QStandardPaths
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (QApplication, QFileDialog, QMainWindow, QMenu, QMessageBox,
                               QLabel, QDockWidget)

from explorer_preview import resources, shell_preview as shell

EXTENSIONS = '.stl .obj .ply .3mf .gltf .glb .amf .drc .step .stp'.split()
HISTORY = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)) / 'DracoViewer/recent.json'


def neighbor(path, direction):
    files = sorted((p for p in path.parent.iterdir() if p.suffix.lower() in EXTENSIONS and p.is_file()),
                   key=lambda p: p.name.casefold())
    return files[(files.index(path) + direction) % len(files)]


def recent(history):
    try:
        names = json.loads(history.read_text('utf-8'))
        return [Path(p) for p in names if isinstance(p, str)] if isinstance(names, list) else []
    except (OSError, ValueError):
        return []


def remember(history, path):
    history.parent.mkdir(parents=True, exist_ok=True)
    with resources.lease(r'Local\DracoHistory-06B7D1B9', .5):
        files = [path] + [p for p in recent(history) if p != path][:9]
        temp = history.with_suffix('.tmp')
        temp.write_text(json.dumps(list(map(str, files))), encoding='utf-8')
        temp.replace(history)


def diagnose(mesh):
    text = shell.describe(mesh, True) + '\n'
    if not len(mesh.faces):
        return text + 'Nuage de points'
    if len(mesh.faces) > 2_000_000 or len(mesh.positions) > 6_000_000:
        return text + 'Diagnostic limité pour préserver la mémoire.'
    # Souder les coordonnées identiques (STL, joints de couleur), trier les arêtes non orientées.
    points, inverse = np.unique(mesh.positions, axis=0, return_inverse=True)
    faces = inverse.reshape(-1)[mesh.faces].astype(np.uint64)
    edges = np.empty((3, len(faces)), np.uint64)
    for i in range(3):
        a, b = faces[:, i], faces[:, (i+1) % 3]
        edges[i] = np.minimum(a, b) * len(points) + np.maximum(a, b)
    _, counts = np.unique(edges, return_counts=True)
    if not np.all(counts == 2):
        return text + 'Étanche : non'
    volume = 0.
    for start in range(0, len(faces), 50000):
        a, b, c = points[faces[start:start+50000]].astype(float).transpose(1, 0, 2)
        volume += np.einsum('ij,ij->', a, np.cross(b, c))
    volume = abs(volume) * shell.mm_per_unit(mesh)**3 / 6000
    masses = '\n'.join(f'{name} {volume*density:.2f} g' for name, density in [('PLA', 1.24), ('PETG', 1.27), ('ASA', 1.07)])
    return text + f'Étanche : oui\nVolume : {volume:.2f} cm³\nMasse pleine estimée :\n{masses}'.replace('.', ',')


def read_model(path):
    if not 0 < path.stat().st_size <= shell.mesh_formats.MAX_INPUT:
        raise ValueError('Fichier vide ou supérieur à 200 Mio.')
    # Ne jamais écrire model.mesh dans le dossier utilisateur.
    with tempfile.TemporaryDirectory() as work:
        return shell.load_model(path, step_output=Path(work) / 'model.mesh')


def spawn(path=None):
    command = [sys.executable, '-I', '-B', '-m', 'explorer_preview.viewer_app']
    if path:
        command.append(str(path.absolute()))
    subprocess.Popen(command)


class Viewer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.path = None
        self.busy = False
        self.canvas = shell.Preview(None, None)
        self.canvas.message = 'Ouvrez ou déposez un fichier 3D.'
        self.canvas.loaded.connect(self.finished)
        self.setCentralWidget(self.canvas)
        self.setWindowTitle('Draco Viewer')
        self.resize(1050, 720)
        self.setAcceptDrops(True)
        bar = self.addToolBar('Fichiers')
        bar.addAction('Ouvrir', self.choose).setShortcut(QKeySequence.StandardKey.Open)
        bar.addAction('Nouvelle fenêtre', lambda: spawn()).setShortcut(QKeySequence.StandardKey.New)
        self.menu = QMenu('Récents', self)
        self.menu.aboutToShow.connect(self.refresh)
        bar.addAction(self.menu.menuAction())
        for direction, label, key in [(-1, 'Précédent', 'Left'), (1, 'Suivant', 'Right')]:
            bar.addAction(label, lambda checked=False, d=direction: self.browse(d)).setShortcut(key)
        dock = QDockWidget('Informations', self)
        self.details = QLabel('Aucun modèle')
        self.details.setWordWrap(True)
        self.details.setMargin(12)
        self.details.setAlignment(Qt.AlignmentFlag.AlignTop)
        dock.setWidget(self.details)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
        bar.addAction(dock.toggleViewAction())

    def refresh(self):
        self.menu.clear()
        for path in recent(HISTORY):
            self.menu.addAction(str(path), lambda checked=False, p=path: self.dispatch(p))

    def choose(self):
        pattern = 'Modèles 3D (' + ' '.join('*' + ext for ext in EXTENSIONS) + ')'
        name, _ = QFileDialog.getOpenFileName(self, 'Ouvrir un modèle', '', pattern)
        if name:
            self.dispatch(Path(name))

    def dispatch(self, path):
        if self.canvas.mesh is not None or self.busy:
            spawn(path)
        else:
            self.open_path(path)

    def dragEnterEvent(self, event):
        if any(Path(url.toLocalFile()).suffix.lower() in EXTENSIONS for url in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = [Path(url.toLocalFile()) for url in event.mimeData().urls() if url.isLocalFile()]
        files = [p for p in paths if p.suffix.lower() in EXTENSIONS]
        if len(files) > resources.limits()['windows']:
            QMessageBox.warning(self, 'Draco Viewer', 'Trop de fichiers pour la limite de fenêtres.')
            return
        for path in files:
            self.dispatch(path)
        event.acceptProposedAction()

    def browse(self, direction):
        if self.path and not self.busy:
            try:
                self.open_path(neighbor(self.path, direction))
            except (OSError, ValueError):
                self.statusBar().showMessage('Dossier ou fichier inaccessible.')

    def open_path(self, path, snapshot=False):
        if self.busy:
            return
        self.busy = True
        self.pending = None if snapshot else path
        self.statusBar().showMessage('En attente du moteur 3D ou chargement…')
        threading.Thread(target=self.worker, args=(path,), daemon=True).start()

    def worker(self, path):
        mesh, message, self.report = None, '', ''
        try:
            with resources.lease(resources.HEAVY, 90):
                if not resources.available():
                    message = 'Réserve mémoire insuffisante. Fermez des applications.'
                else:
                    mesh = read_model(path)
                    self.report = diagnose(mesh)
        except TimeoutError:
            message = 'Moteur 3D occupé. Réessayez dans un instant.'
        except Exception:
            message = 'Lecture impossible : vérifiez le format et les limites (64 Mio Draco, 200 Mio sinon).'
        self.canvas.loaded.emit(mesh, message)

    def finished(self, mesh, message):
        self.busy = False
        self.statusBar().showMessage(message)
        if mesh is None:
            return
        self.path = self.pending
        self.canvas.reset_view()
        self.canvas.points = []
        self.details.setText(self.report)
        self.setWindowTitle((self.path.name if self.path else 'Copie de l’aperçu') + ' — Draco Viewer')
        self.canvas.setFocus()
        if self.path:
            try:
                remember(HISTORY, self.path)
            except OSError:
                pass

    def closeEvent(self, event):
        if self.busy:
            self.statusBar().showMessage('Attendez la fin du chargement avant de fermer.')
            event.ignore()
            return
        if self.canvas.renderer:
            self.canvas.renderer.close()
        super().closeEvent(event)


def main():
    parser = argparse.ArgumentParser(description='Afficher un modèle 3D')
    parser.add_argument('file', nargs='?', type=Path)
    parser.add_argument('--snapshot', type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.snapshot:
        # Le pont lance cette copie avec LocalLow comme répertoire de travail.
        tempfile.tempdir = str(Path.cwd())
    app = QApplication([])
    limit = resources.limits()['windows']
    try:
        with resources.lease(r'Local\DracoViewer-06B7D1B9-', slots=limit), tempfile.TemporaryDirectory() as work:
            window = Viewer()
            window.show()
            if args.snapshot:
                import msvcrt
                path = Path(work) / 'input.drc'
                with os.fdopen(msvcrt.open_osfhandle(args.snapshot, os.O_RDONLY | os.O_BINARY), 'rb') as src:
                    if not 0 < os.fstat(src.fileno()).st_size <= shell.mesh_formats.MAX_INPUT:
                        raise ValueError('Copie de l’aperçu trop volumineuse.')
                    with path.open('wb') as dst:
                        shutil.copyfileobj(src, dst)
                window.open_path(path, snapshot=True)
            elif args.file:
                window.open_path(args.file.absolute())
            return app.exec()
    except TimeoutError:
        QMessageBox.warning(None, 'Draco Viewer', f'Limite de {limit} fenêtres atteinte. Fermez une fenêtre.')
        return 1


if __name__ == '__main__':
    sys.exit(main())
