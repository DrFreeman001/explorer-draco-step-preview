"""Tests de régression v0.6.0 : NAS Turbo, repli 3MF géant, cache STEP LRU et compagnon PolyVault 3D."""
from __future__ import annotations

import importlib.util
import io
import os
import winreg
import zipfile
from pathlib import Path

import numpy as np
import pytest
from PySide6.QtGui import QColor, QImage

from explorer_preview import shell_preview, step_preview, viewer_app

_REG_SPEC = importlib.util.spec_from_file_location(
    'preview_register_v060', Path(__file__).parents[1] / 'windows/preview/register.py'
)
register = importlib.util.module_from_spec(_REG_SPEC)
_REG_SPEC.loader.exec_module(register)


def test_polyvault_companion_thumbnail_handler_is_taken_over_reversibly(monkeypatch):
    """PolyVaultThumbProvider ({8E64D3A1-...}) sur .stp/.drc est pris en relais sans erreur."""
    pv_clsid = '{8E64D3A1-7F42-4B9E-A5C1-3D9F2E8B4C70}'

    def read(path, name, root=winreg.HKEY_CURRENT_USER):
        if path == 'SystemFileAssociations\\.stp\\shellex\\{E357FCCD-A995-4576-B01F-234630154E96}':
            return [pv_clsid, winreg.REG_SZ]
        return None

    monkeypatch.setattr(register, 'current', read)
    replace = set()
    rows = {(p, v) for p, _n, v in register.values(replace)}
    target = 'Software\\Classes\\SystemFileAssociations\\.stp\\shellex\\{E357FCCD-A995-4576-B01F-234630154E96}'
    assert (target, register.THUMB) in rows
    assert target in replace


def test_giant_3mf_falls_back_to_embedded_png_thumbnail(qapp, tmp_path, monkeypatch):
    """Un .3mf dépassant la limite de maillage utilise sa miniature PNG embarquée."""
    img = QImage(32, 32, QImage.Format.Format_ARGB32)
    img.fill(QColor(220, 90, 40))
    from PySide6.QtCore import QBuffer, QIODevice

    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, 'PNG')
    png_bytes = bytes(buf.data())

    tmf = tmp_path / 'giant.3mf'
    with zipfile.ZipFile(tmf, 'w') as zf:
        zf.writestr('Metadata/plate_1.png', png_bytes)
        zf.writestr('3D/3dmodel.model', '<model/>')

    monkeypatch.setattr(shell_preview, 'load_model', lambda _p: (_ for _ in ()).throw(ValueError('3MF exceeds preview limit')))
    thumb, simplified = shell_preview.render_thumbnail(tmf, 64)
    assert simplified is True
    assert thumb.width() == 64 and thumb.height() == 64
    center = thumb.pixelColor(32, 32)
    assert center.red() > 180 and center.blue() < 80


def test_neighbor_uses_scandir_and_fast_diagnose(tmp_path):
    (tmp_path / 'a.stl').write_bytes(b'x')
    (tmp_path / 'b.drc').write_bytes(b'x')
    (tmp_path / 'c.txt').write_bytes(b'x')
    assert viewer_app.neighbor(tmp_path / 'a.stl', 1) == tmp_path / 'b.drc'
    assert viewer_app.neighbor(tmp_path / 'b.drc', -1) == tmp_path / 'a.stl'

    # Diagnostic d'un cube fermé via soudure binaire 12 octets
    from explorer_preview.preview_rendering import prepare_arrays

    v = np.array([[0, 0, 0], [10, 0, 0], [10, 10, 0], [0, 10, 0],
                  [0, 0, 10], [10, 0, 10], [10, 10, 10], [0, 10, 10]], np.float32)
    f = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4],
                  [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]], np.uint32)
    text = viewer_app.diagnose(prepare_arrays(v, f))
    assert ('1,00 cm' in text) or ('1.00 cm' in text)


def test_step_cache_enforces_byte_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(step_preview, 'CACHE_MAX_BYTES', 150)
    names = ['%064x.mesh' % i for i in range(3)]
    for age, name in enumerate(names):
        (tmp_path / name).write_bytes(b'x' * 100)
        os.utime(tmp_path / name, (2000 - age, 2000 - age))
    step_preview.prune_cache(tmp_path, now=2001)
    # 100 octets gardé, le 2e ferait 200 > 150 -> seul le plus récent reste
    assert [p.name for p in tmp_path.iterdir()] == [names[0]]
