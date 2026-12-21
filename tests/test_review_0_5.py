"""Défauts trouvés à la relecture de la 0.5.0."""
import importlib.util
from pathlib import Path

import DracoPy
import numpy as np
import pytest

from explorer_preview import preview_rendering as render, resources, shell_preview as shell

ROOT = Path(__file__).resolve().parents[1]
OBJ = b'v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n'


@pytest.mark.parametrize('channels', [3, 4])
def test_draco_cloud_keeps_its_colors(channels):
    points = np.random.default_rng(1).random((50, 3)).astype(np.float32)
    colors = np.full((50, channels), 255, np.uint8)
    colors[:, 1:3] = 0
    mesh = render.decode_mesh(DracoPy.encode(points, colors=colors))
    # Le rendu accepte trois ou quatre composantes.
    assert mesh.colors.shape == (50, channels)
    assert mesh.colors[0, :3].tolist() == [255, 0, 0]


def test_commit_guard_does_not_scale_with_the_reserve():
    # PC de 128 Go, 60 Go libres, 15 Go d'engagement restant : un aperçu plafonné à 3 Go doit passer.
    assert resources.budget(125.6, 60, 14, 0)
    assert not resources.budget(125.6, 60, 4, 0)
    assert not resources.budget(125.6, 10, 60, 0)


def test_browsing_goes_past_an_unreadable_file(qapp, qtbot, tmp_path, monkeypatch):
    from explorer_preview import viewer_app as app
    monkeypatch.setattr(app, 'HISTORY', tmp_path / 'recent.json')
    monkeypatch.setattr(app.resources, 'available', lambda: True)
    for name, data in (('a.obj', OBJ), ('b.obj', b'illisible'), ('c.obj', OBJ)):
        (tmp_path / name).write_bytes(data)
    window = app.Viewer()
    qtbot.addWidget(window)
    with qtbot.waitSignal(window.canvas.loaded):
        window.open_path(tmp_path / 'a.obj')
    for _ in range(2):
        with qtbot.waitSignal(window.canvas.loaded):
            window.browse(1)
    assert window.path == tmp_path / 'c.obj'


def test_closing_while_loading_is_honoured(qapp, qtbot, tmp_path, monkeypatch):
    from explorer_preview import viewer_app as app
    window = app.Viewer()
    qtbot.addWidget(window)
    window.show()
    window.busy = True
    window.close()
    assert not window.isVisible()
    window.finished(None, '')
    assert not window.busy and not window.isVisible()


def test_interface_follows_the_windows_language(qapp, monkeypatch):
    from PySide6.QtWidgets import QToolButton
    monkeypatch.setattr(shell, 'FRENCH', False)
    canvas = shell.Preview(None, None)
    labels = [b.text() for b in canvas.hud.findChildren(QToolButton)]
    assert labels[:3] == ['Reset view', 'Views', 'Measure']
    canvas.close()


def _configure(app: Path):
    source = ROOT / 'windows/installer/configure_installed.py'
    target = app / 'windows/preview/configure_installed.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(source.read_bytes())
    spec = importlib.util.spec_from_file_location('configured', target)
    spec.loader.exec_module(importlib.util.module_from_spec(spec))
    return app / 'windows/preview/build/preview.ini'


def test_update_keeps_the_user_limits(tmp_path):
    ini = _configure(tmp_path)
    assert '[limits]' not in ini.read_text('utf-16')
    ini.write_text('[helper]\npython=ancien\nscript=ancien\n\n[limits]\npreviews=2\nwindows=6\n', encoding='utf-16')
    _configure(tmp_path)
    text = ini.read_text('utf-16')
    assert 'previews=2' in text and 'windows=6' in text
    assert 'ancien' not in text and text.count('[helper]') == 1
