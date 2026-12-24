"""Aquisição por HTTPS e decodificação completa do JPEG em RAM."""

import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from io import BytesIO

import requests
from PIL import Image

from .domain import Blocked, InvalidImage, Report, Retry, parse

LIMIT = 100 * 1024**2
SIZE = (5424, 5424)
BASE = "https://cdn.star.nesdis.noaa.gov/GOES19/ABI/FD/GEOCOLOR/"


def url(stamp: str) -> str:
    parse(stamp)
    return f"{BASE}{stamp}_GOES19-ABI-FD-GEOCOLOR-5424x5424.jpg"


def retry_after(value: str) -> float:
    try:
        if value.isascii() and value.isdigit():
            return int(value) if len(value) <= 9 else 86400
        return max(
            0, (parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds()
        )
    except (TypeError, ValueError, OverflowError):
        return 0


def validate(data: bytes) -> None:
    try:
        with Image.open(BytesIO(data), formats=["JPEG"]) as image:
            if image.size != SIZE:
                raise InvalidImage(f"Dimensões inesperadas {image.size}")
            image.load()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise InvalidImage("JPEG ilegível ou incompleto") from exc


class NOAA:
    def __init__(self, session: requests.Session, report: Report):
        self.session = session
        self.report = report

    def fetch(self, stamp: str) -> bytes | None:
        try:
            with self.session.get(
                url(stamp),
                timeout=(10, 60),
                stream=True,
                headers={"User-Agent": "geostationaryWallpaper/Windows"},
                allow_redirects=False,
            ) as response:
                code = response.status_code
                if code == 404:
                    return None
                if code in (408, 429) or code >= 500:
                    raise Retry(
                        f"HTTP {code}",
                        retry_after(response.headers.get("Retry-After", "")),
                    )
                if code != 200:
                    raise Blocked(f"HTTP inesperado {code}")
                length = response.headers.get("Content-Length", "")
                if length.isdigit() and (len(length) > 12 or int(length) > LIMIT):
                    raise InvalidImage("Arquivo acima de 100 MiB")
                start = time.monotonic()
                with BytesIO() as buffer:
                    for chunk in response.iter_content(chunk_size=65536):
                        if time.monotonic() - start > 180:
                            raise Retry("Tempo de transferência excedido")
                        if buffer.tell() + len(chunk) > LIMIT:
                            raise InvalidImage("Limite de download excedido")
                        buffer.write(chunk)
                        self.report("download", f"{buffer.tell() / 1048576:.2f} MiB")
                    data = buffer.getvalue()
        except requests.RequestException as exc:
            raise Retry(type(exc).__name__) from exc
        self.report("fase", "Validando JPEG em RAM")
        validate(data)
        return data
