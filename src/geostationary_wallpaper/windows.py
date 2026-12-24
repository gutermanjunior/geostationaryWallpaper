"""Integração nativa com o desktop Windows por meio de Unicode."""

import ctypes
from ctypes import wintypes
from pathlib import Path


class Windows:
    def __init__(self):
        self.spi = ctypes.WinDLL("user32", use_last_error=True).SystemParametersInfoW
        self.spi.argtypes = [
            wintypes.UINT,
            wintypes.UINT,
            ctypes.c_void_p,
            wintypes.UINT,
        ]
        self.spi.restype = wintypes.BOOL

    def apply(self, path: Path) -> None:
        """SPI_SETDESKWALLPAPER com atualização do perfil e notificação."""
        name = ctypes.create_unicode_buffer(str(path.resolve(strict=True)))
        ctypes.set_last_error(0)
        if not self.spi(0x14, 0, name, 0x01 | 0x02):
            raise ctypes.WinError(ctypes.get_last_error())

    def current(self) -> Path | None:
        name = ctypes.create_unicode_buffer(32768)
        if self.spi(0x73, len(name), name, 0) and name.value:
            return Path(name.value)
        return None
