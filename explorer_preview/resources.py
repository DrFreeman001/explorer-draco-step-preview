"""Baux de session : le dernier CloseHandle (même après crash) libère la place."""
from contextlib import contextmanager
import ctypes as ct
import sys
import threading
import time

HEAVY = r'Local\DracoHeavyLoad-06B7D1B9'
_local = {}


def _claim(name):
    if sys.platform != 'win32':
        lock = _local.setdefault(name, threading.Lock())
        return lock.release if lock.acquire(False) else None
    kernel = ct.WinDLL('kernel32', use_last_error=True)
    adv = ct.WinDLL('advapi32', use_last_error=True)
    class Security(ct.Structure):
        _fields_ = [('size', ct.c_ulong), ('descriptor', ct.c_void_p), ('inherit', ct.c_int)]
    sd = ct.c_void_p()
    if not adv.ConvertStringSecurityDescriptorToSecurityDescriptorW('S:(ML;;NW;;;LW)', 1, ct.byref(sd), None):
        raise ct.WinError(ct.get_last_error())
    try:
        attrs = Security(ct.sizeof(Security), sd, 0)
        kernel.CreateEventW.restype = ct.c_void_p
        ct.set_last_error(0)
        handle = kernel.CreateEventW(ct.byref(attrs), True, False, name)
        status = ct.get_last_error()
    finally:
        kernel.LocalFree(sd)
    if not handle:
        raise ct.WinError(status)
    def release():
        kernel.CloseHandle(ct.c_void_p(handle))
    if status == 183:  # ERROR_ALREADY_EXISTS
        release()
        return None
    return release


@contextmanager
def lease(name, timeout=0, slots=None):
    deadline = time.monotonic() + timeout
    while True:
        names = [name] if slots is None else [name + str(n) for n in range(slots)]
        for key in names:
            release = _claim(key)
            if release:
                try:
                    yield
                finally:
                    release()
                return
        if time.monotonic() >= deadline:
            raise TimeoutError('Toutes les places sont occupées.')
        time.sleep(.05)


def limits():
    from pathlib import Path
    config = Path(__file__).resolve().parents[1] / 'windows/preview/build/preview.ini'
    values = {'windows': 4, 'reserveGiB': 0}
    if sys.platform == 'win32':
        for key, maximum in [('windows', 8), ('reserveGiB', 1024)]:
            value = ct.windll.kernel32.GetPrivateProfileIntW('limits', key, values[key], str(config))
            if 1 <= value <= maximum:
                values[key] = value
    return values


def budget(total, free, commit, reserve):
    reserve = reserve or max(2, int(total / 10))
    # L'engagement couvre un auxiliaire plafonné à 3 Gio, plus 2 Gio de marge : il ne suit pas la taille de la RAM.
    return free >= reserve and commit >= 5


def available():
    if sys.platform != 'win32':
        return True
    class Status(ct.Structure):
        _fields_ = [('size', ct.c_ulong), ('load', ct.c_ulong), ('sizes', ct.c_ulonglong * 7)]
    mem = Status(ct.sizeof(Status))
    if not ct.windll.kernel32.GlobalMemoryStatusEx(ct.byref(mem)):
        return False
    total, free, _, commit = [n / (1 << 30) for n in mem.sizes[:4]]
    return budget(total, free, commit, limits()['reserveGiB'])
