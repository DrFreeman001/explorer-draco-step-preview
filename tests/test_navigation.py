import numpy as np
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtTest import QTest
from explorer_preview import shell_preview as shell, mesh_formats, preview_rendering


def test_indexed_colors():
    mesh = mesh_formats.load_obj(b"v 0 0 0 1 0 0\nv 1 0 0 0 1 0\nv 1 1 0 0 0 1\nv 0 1 0 1 1 1\nf 1 2 3 4")
    assert len(mesh.positions) == 4
    assert mesh.faces.tolist() == [[0, 1, 2], [0, 2, 3]]
    assert mesh.colors[2].tolist() == [0, 0, 255, 255]


def test_pick_chunks(cube, monkeypatch):
    mesh = preview_rendering.prepare_arrays(cube.positions, cube.faces)
    monkeypatch.setattr(shell, 'PICK_CHUNK', 1)
    with np.errstate(all='raise'):
        hit = shell.pick(mesh, 220, 160, 400, 300, 0, 90, 1, (20, 10))
    assert hit == pytest.approx([0, 0, .5])


def test_camera(qapp, cube):
    w = shell.Preview(None, None)
    w.resize(400, 300)
    w.mesh = preview_rendering.prepare_arrays(cube.positions, cube.faces)
    w.zoom_at(QPointF(300, 150), 2)
    assert w.offset() == pytest.approx((-100, 0))
    QTest.keyClick(w, Qt.Key.Key_R)
    assert w.offset() == pytest.approx((0, 0)) and w.zoom == 1
    w.orbit(0, 500)
    assert w.pitch == 89.9
    w.orbit(0, -500)
    assert w.pitch == -89.9
    QTest.keyClick(w, Qt.Key.Key_H)
    assert w.hud.isHidden()
    w.close()
