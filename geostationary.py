# =============================================================================
# GEOSTATIONARY WALLPAPER
#
# Arquivo: geostationary.py
# Projeto: geostationaryWallpaper
# Revisão: 2026-12-24
#
# Objetivo:
#   Obter periodicamente a imagem Full Disk mais recente do satélite
#   GOES-19, disponibilizada pela NOAA, e utilizá-la como papel de
#   parede do Microsoft Windows.
#
# Compatibilidade:
#   Python >= 3.12
#   Microsoft Windows
#
# Dependências externas:
#   requests
#   Pillow
#
# Arquitetura operacional:
#   1. Gerar candidatos temporais em UTC, na resolução de 10 minutos.
#   2. Consultar os candidatos em ordem cronológica decrescente.
#   3. Baixar o conteúdo da imagem para a memória RAM.
#   4. Validar formato, dimensões e integridade da imagem.
#   5. Criar um arquivo temporário, necessário à API nativa do Windows.
#   6. Aplicar o wallpaper por meio de SystemParametersInfoW.
#   7. Registrar o estado e remover temporários obsoletos.
#
# Política de armazenamento:
#   O conteúdo é recebido e validado em memória. A API Win32 utilizada
#   para definir o wallpaper recebe um caminho de arquivo, não um buffer
#   de memória. Portanto, a imagem aplicada precisa ser materializada
#   temporariamente no sistema de arquivos.
#
#   O arquivo temporário ativo é preservado enquanto for necessário ao
#   wallpaper. Não há armazenamento permanente de histórico de imagens.
#
# Política de seleção:
#   Selecionar a imagem válida mais recente encontrada na NOAA.
#   Nunca substituir uma imagem aplicada por outra de timestamp anterior.
#
# Política de falhas:
#   Preservar o wallpaper atual diante de falhas de rede, download,
#   validação ou aplicação. Repetir falhas transitórias com backoff
#   exponencial limitado.
#
# Observação:
#   A resolução temporal nominal do produto é de 10 minutos. O atraso
#   de publicação da NOAA é variável; PUBLICATION_DELAY_MINUTES é uma
#   estimativa operacional, não uma garantia de disponibilidade.
# =============================================================================


# =============================================================================
# IMPORTS
# =============================================================================

import ctypes
import datetime
import hashlib
import json
import os
import tempfile
import time
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image


# =============================================================================
# CONFIGURAÇÃO DO PRODUTO GOES / NOAA
# =============================================================================

GOES_SATELLITE = "GOES19"
GOES_INSTRUMENT = "ABI"
GOES_SECTOR = "FD"
GOES_PRODUCT = "GEOCOLOR"
GOES_RESOLUTION = "5424x5424"

GOES_BASE_URL = "https://cdn.star.nesdis.noaa.gov"

# Resolução temporal nominal do produto ABI Full Disk.
GOES_INTERVAL_MINUTES = 10

# Atraso estimado para evitar consultar exclusivamente imagens ainda
# não publicadas. A disponibilidade efetiva depende da NOAA.
PUBLICATION_DELAY_MINUTES = 20

# Janela máxima de procura retrospectiva.
# Com resolução de 10 minutos e janela de 180 minutos, são avaliados
# no máximo 19 timestamps, incluindo os extremos.
MAX_LOOKBACK_MINUTES = 180

# Limites de comunicação e validação.
HTTP_CONNECT_TIMEOUT_SECONDS = 10
HTTP_READ_TIMEOUT_SECONDS = 60
MAX_DOWNLOAD_BYTES = 100 * 1024 * 1024
DOWNLOAD_CHUNK_SIZE = 64 * 1024

# Intervalo nominal entre ciclos de atualização.
INTERVALO_ATUALIZACAO = 10 * 60

# Política de retry para falhas transitórias.
RETRY_DELAYS_SECONDS = (10, 20, 40, 80, 160, 300)

# Identificação da aplicação e dos arquivos temporários.
APP_NAME = "geostationaryWallpaper"
TEMP_DIRECTORY = Path(tempfile.gettempdir()) / APP_NAME
STATE_FILENAME = "state.json"
TEMP_IMAGE_PREFIX = "wallpaper_"

# Identificação do wallpaper pela API Win32.
SPI_SETDESKWALLPAPER = 0x0014
SPI_GETDESKWALLPAPER = 0x0073

SPIF_UPDATEINIFILE = 0x0001
SPIF_SENDCHANGE = 0x0002

# Identificador HTTP para facilitar diagnóstico no servidor.
HTTP_USER_AGENT = "geostationaryWallpaper/2.0"


# =============================================================================
# ESTRUTURAS DE DADOS E EXCEÇÕES
# =============================================================================

@dataclass(frozen=True)
class ImageCandidate:
    """Representa um candidato temporal de imagem GOES."""

    timestamp: datetime.datetime
    filename: str
    url: str


@dataclass(frozen=True)
class DownloadedImage:
    """Representa uma imagem baixada e validada em memória."""

    candidate: ImageCandidate
    content: bytes
    sha256: str
    width: int
    height: int


@dataclass(frozen=True)
class ApplicationState:
    """Representa a última imagem aplicada com sucesso."""

    timestamp: str
    filename: str
    sha256: str


class RetryableDownloadError(Exception):
    """Indica uma falha de comunicação que permite nova tentativa."""


class InvalidImageError(Exception):
    """Indica que o conteúdo recebido não constitui uma imagem válida."""


# =============================================================================
# FUNÇÕES TEMPORAIS
# =============================================================================

def fdatahora(delay=20):
    """
    Retorna o identificador temporal GOES no formato YYYYDDDHHmm.

    O instante é calculado em UTC e os minutos são truncados para o
    múltiplo de 10 imediatamente inferior.

    O parâmetro delay representa um atraso em minutos em relação
    ao relógio UTC atual.
    """

    agora_goes = (
        datetime.datetime.now(datetime.UTC)
        - datetime.timedelta(minutes=delay)
    )

    agora_goes = agora_goes.replace(
        minute=(agora_goes.minute // GOES_INTERVAL_MINUTES)
        * GOES_INTERVAL_MINUTES,
        second=0,
        microsecond=0,
    )

    return agora_goes.strftime("%Y%j%H%M")


def parse_timestamp(timestamp):
    """Converte YYYYDDDHHmm em datetime consciente de UTC."""

    instante = datetime.datetime.strptime(timestamp, "%Y%j%H%M")
    return instante.replace(tzinfo=datetime.UTC)


def format_timestamp(instant):
    """Converte datetime para YYYYDDDHHmm, normalizado em UTC."""

    if instant.tzinfo is None:
        raise ValueError("O datetime informado precisa possuir fuso horário.")

    instant_utc = instant.astimezone(datetime.UTC)

    instant_utc = instant_utc.replace(
        minute=(instant_utc.minute // GOES_INTERVAL_MINUTES)
        * GOES_INTERVAL_MINUTES,
        second=0,
        microsecond=0,
    )

    return instant_utc.strftime("%Y%j%H%M")


def generate_candidates(
    now=None,
    publication_delay=PUBLICATION_DELAY_MINUTES,
    lookback_minutes=MAX_LOOKBACK_MINUTES,
):
    """
    Gera candidatos temporais em ordem decrescente.

    O primeiro elemento corresponde ao timestamp mais recente que,
    considerando o atraso de publicação configurado, pode estar
    disponível na NOAA.
    """

    if now is None:
        now = datetime.datetime.now(datetime.UTC)

    if now.tzinfo is None:
        raise ValueError("O instante de referência precisa possuir fuso horário.")

    if publication_delay < 0:
        raise ValueError("publication_delay não pode ser negativo.")

    if lookback_minutes < 0:
        raise ValueError("lookback_minutes não pode ser negativo.")

    instante_limite = now.astimezone(datetime.UTC) - datetime.timedelta(
        minutes=publication_delay
    )

    instante_limite = instante_limite.replace(
        minute=(instante_limite.minute // GOES_INTERVAL_MINUTES)
        * GOES_INTERVAL_MINUTES,
        second=0,
        microsecond=0,
    )

    quantidade_intervalos = lookback_minutes // GOES_INTERVAL_MINUTES

    candidatos = []

    for indice in range(quantidade_intervalos + 1):
        instante = instante_limite - datetime.timedelta(
            minutes=indice * GOES_INTERVAL_MINUTES
        )

        timestamp = instante.strftime("%Y%j%H%M")
        filename = fdownload_file_from_timestamp(timestamp)

        candidatos.append(
            ImageCandidate(
                timestamp=instante,
                filename=filename,
                url=furl(filename),
            )
        )

    return candidatos


# =============================================================================
# NOMENCLATURA E ENDEREÇOS NOAA
# =============================================================================

def fdownload_file_from_timestamp(timestamp):
    """Gera o nome do arquivo correspondente a um timestamp GOES."""

    # A validação também impede a montagem de nomes com timestamps
    # incompatíveis com o formato temporal esperado.
    parse_timestamp(timestamp)

    return (
        f"{timestamp}_"
        f"{GOES_SATELLITE}-"
        f"{GOES_INSTRUMENT}-"
        f"{GOES_SECTOR}-"
        f"{GOES_PRODUCT}-"
        f"{GOES_RESOLUTION}.jpg"
    )


def fdownload_file(delay=20):
    """Retorna o nome do arquivo GOES correspondente ao atraso informado."""

    return fdownload_file_from_timestamp(fdatahora(delay))


def furl(nome_arquivo, delay=20):
    """Retorna a URL completa do arquivo GOES."""

    return (
        f"{GOES_BASE_URL}/"
        f"{GOES_SATELLITE}/"
        f"{GOES_INSTRUMENT}/"
        f"{GOES_SECTOR}/"
        f"{GOES_PRODUCT}/"
        f"{nome_arquivo}"
    )


# =============================================================================
# COMPATIBILIDADE COM FUNÇÕES DA IMPLEMENTAÇÃO ANTERIOR
#
# As funções abaixo são mantidas para compatibilidade com scripts,
# testes e procedimentos que ainda utilizem a implementação anterior.
# O novo fluxo principal não utiliza download em lote nem limpeza de
# imagens históricas no diretório de trabalho.
# =============================================================================

def imprimir(array):
    """Imprime os elementos de uma sequência."""

    for item in array:
        print(item)


def entrada_horas():
    """Mantém a configuração histórica de uma hora de consulta."""

    entrada = 1

    if entrada == "":
        horas = 1 / 3
    else:
        horas = int(entrada)

    return horas


def fdeltas(horas=2):
    """Retorna os atrasos históricos em intervalos de 10 minutos."""

    if horas <= 0:
        return []

    deltas = []

    for delta in range(int(horas * 60 + 20), 10, -10):
        deltas.append(delta)

    return deltas


def flistapasta(mostrar=False):
    """Retorna os arquivos ordenados do diretório de trabalho."""

    arquivos = sorted(
        entrada
        for entrada in os.listdir()
        if os.path.isfile(entrada)
        and entrada != os.path.basename(__file__)
    )

    if mostrar:
        imprimir(arquivos)

    return arquivos


def fexiste(nome_arquivo):
    """Verifica se um arquivo existe no diretório de trabalho."""

    existe = nome_arquivo in flistapasta()

    if existe:
        print(f"{nome_arquivo} já existe")

    return existe


def fdownload(nome, url, existe):
    """
    Implementação histórica de download para arquivo.

    Mantida exclusivamente para compatibilidade. O novo fluxo utiliza
    download_image(), que mantém o conteúdo em memória até a aplicação.
    """

    if existe:
        return True

    arquivo_temporario = nome + ".part"

    try:
        with requests.get(
            url,
            timeout=(HTTP_CONNECT_TIMEOUT_SECONDS, HTTP_READ_TIMEOUT_SECONDS),
            stream=True,
            headers={"User-Agent": HTTP_USER_AGENT},
        ) as resposta:

            if resposta.status_code == 404:
                print(f"Erro 404 - Arquivo não encontrado: {nome}")
                return False

            resposta.raise_for_status()

            with open(arquivo_temporario, "wb") as arquivo:
                for bloco in resposta.iter_content(
                    chunk_size=DOWNLOAD_CHUNK_SIZE
                ):
                    if bloco:
                        arquivo.write(bloco)

        with Image.open(arquivo_temporario) as imagem:
            imagem.verify()

        os.replace(arquivo_temporario, nome)

        print(f"Baixado e validado: {nome}")
        return True

    except requests.exceptions.RequestException as erro:
        print(f"Erro de comunicação HTTP: {erro}")
        return False

    except (OSError, ValueError, SyntaxError) as erro:
        print(f"Erro de gravação ou validação da imagem: {erro}")
        return False

    finally:
        try:
            if os.path.exists(arquivo_temporario):
                os.remove(arquivo_temporario)
        except OSError as erro:
            print(f"Erro ao remover arquivo temporário: {erro}")


# =============================================================================
# DOWNLOAD E VALIDAÇÃO EM MEMÓRIA
# =============================================================================

def validate_image_bytes(content):
    """
    Valida uma imagem JPEG recebida em memória.

    A validação inclui:
      - conteúdo não vazio;
      - formato JPEG;
      - dimensões esperadas;
      - decodificação integral da imagem.

    A imagem não é gravada em disco durante esta etapa.
    """

    if not content:
        raise InvalidImageError("O conteúdo recebido está vazio.")

    try:
        with Image.open(BytesIO(content)) as imagem:
            if imagem.format != "JPEG":
                raise InvalidImageError(
                    f"Formato inesperado: {imagem.format!r}; esperado JPEG."
                )

            dimensoes_esperadas = tuple(
                int(valor) for valor in GOES_RESOLUTION.split("x")
            )

            if imagem.size != dimensoes_esperadas:
                raise InvalidImageError(
                    f"Dimensões inesperadas: {imagem.size}; "
                    f"esperadas: {dimensoes_esperadas}."
                )

            largura, altura = imagem.size

            # Força a decodificação dos dados, permitindo detectar
            # arquivos truncados ou com conteúdo JPEG inconsistente.
            imagem.load()

    except InvalidImageError:
        raise

    except (OSError, ValueError, SyntaxError) as erro:
        raise InvalidImageError(
            f"Não foi possível decodificar a imagem: {erro}"
        ) from erro

    return largura, altura


def download_image(candidate, session=None):
    """
    Baixa uma imagem candidata para memória RAM e valida seu conteúdo.

    Retorno:
      DownloadedImage: imagem válida.
      None: servidor respondeu HTTP 404.

    Exceções:
      RetryableDownloadError: falha de rede ou erro HTTP transitório.
      InvalidImageError: conteúdo recebido não corresponde a uma imagem válida.
    """

    cliente = session or requests.Session()

    try:
        with cliente.get(
            candidate.url,
            timeout=(HTTP_CONNECT_TIMEOUT_SECONDS, HTTP_READ_TIMEOUT_SECONDS),
            stream=True,
            headers={"User-Agent": HTTP_USER_AGENT},
        ) as resposta:

            if resposta.status_code == 404:
                return None

            if resposta.status_code == 429 or resposta.status_code >= 500:
                raise RetryableDownloadError(
                    f"Servidor NOAA respondeu HTTP {resposta.status_code}."
                )

            try:
                resposta.raise_for_status()
            except requests.exceptions.HTTPError as erro:
                raise RetryableDownloadError(
                    f"Erro HTTP ao consultar {candidate.filename}: {erro}"
                ) from erro

            conteudo = bytearray()

            for bloco in resposta.iter_content(
                chunk_size=DOWNLOAD_CHUNK_SIZE
            ):
                if not bloco:
                    continue

                conteudo.extend(bloco)

                if len(conteudo) > MAX_DOWNLOAD_BYTES:
                    raise InvalidImageError(
                        "O download excedeu o limite máximo configurado."
                    )

        content = bytes(conteudo)
        largura, altura = validate_image_bytes(content)

        digest = hashlib.sha256(content).hexdigest()

        return DownloadedImage(
            candidate=candidate,
            content=content,
            sha256=digest,
            width=largura,
            height=altura,
        )

    except RetryableDownloadError:
        raise

    except InvalidImageError:
        raise

    except requests.exceptions.RequestException as erro:
        raise RetryableDownloadError(
            f"Falha de comunicação durante o download: {erro}"
        ) from erro

    finally:
        if session is None:
            cliente.close()


def find_latest_image(
    last_applied_timestamp=None,
    now=None,
    session=None,
):
    """
    Localiza e baixa a imagem válida mais recente disponível.

    Os candidatos são consultados em ordem decrescente. Um HTTP 404
    indica que aquele timestamp ainda não está disponível e permite
    consultar o candidato imediatamente anterior.

    Se houver falha transitória de comunicação, a procura é
    interrompida para que a política de retry seja aplicada.

    Imagens anteriores ou iguais ao último timestamp aplicado
    são ignoradas.
    """

    if last_applied_timestamp is not None:
        ultimo_timestamp = parse_timestamp(last_applied_timestamp)
    else:
        ultimo_timestamp = None

    candidatos = generate_candidates(now=now)

    cliente = session or requests.Session()

    try:
        for candidate in candidatos:

            if (
                ultimo_timestamp is not None
                and candidate.timestamp <= ultimo_timestamp
            ):
                continue

            try:
                imagem = download_image(candidate, session=cliente)

            except InvalidImageError as erro:
                print(
                    f"Imagem candidata inválida: "
                    f"{candidate.filename} | {erro}"
                )
                continue

            if imagem is None:
                continue

            print(
                f"Imagem disponível: {candidate.filename} "
                f"| SHA-256: {imagem.sha256}"
            )

            return imagem

        return None

    finally:
        if session is None:
            cliente.close()


# =============================================================================
# ARMAZENAMENTO TEMPORÁRIO E ESTADO DA APLICAÇÃO
# =============================================================================

def ensure_temp_directory():
    """Cria o diretório temporário da aplicação, se necessário."""

    TEMP_DIRECTORY.mkdir(parents=True, exist_ok=True)
    return TEMP_DIRECTORY


def state_file_path():
    """Retorna o caminho do arquivo de estado operacional."""

    return ensure_temp_directory() / STATE_FILENAME


def load_state():
    """
    Recupera o estado da última imagem aplicada.

    O estado é persistido em JSON para evitar que uma reinicialização
    faça o programa voltar a consultar e aplicar imagens antigas.
    """

    caminho = state_file_path()

    if not caminho.is_file():
        return None

    try:
        with caminho.open("r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)

        timestamp = dados["timestamp"]
        filename = dados["filename"]
        digest = dados["sha256"]

        parse_timestamp(timestamp)

        caminho_imagem = TEMP_DIRECTORY / filename

        if not caminho_imagem.is_file():
            print(
                "Arquivo de estado encontrado, mas a imagem temporária "
                "correspondente não existe."
            )
            return None

        return ApplicationState(
            timestamp=timestamp,
            filename=filename,
            sha256=digest,
        )

    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as erro:
        print(f"Não foi possível recuperar o estado anterior: {erro}")
        return None


def save_state(state):
    """Grava o estado operacional de maneira atômica."""

    caminho = state_file_path()
    temporario = caminho.with_suffix(".json.part")

    dados = {
        "timestamp": state.timestamp,
        "filename": state.filename,
        "sha256": state.sha256,
    }

    try:
        with temporario.open("w", encoding="utf-8", newline="\n") as arquivo:
            json.dump(dados, arquivo, ensure_ascii=False, indent=4)
            arquivo.write("\n")
            arquivo.flush()
            os.fsync(arquivo.fileno())

        os.replace(temporario, caminho)

    finally:
        try:
            if temporario.exists():
                temporario.unlink()
        except OSError as erro:
            print(f"Não foi possível remover o estado temporário: {erro}")


def create_temp_image(downloaded_image):
    """
    Materializa a imagem validada em arquivo temporário.

    O conteúdo permanece em RAM até esta etapa. A gravação em disco
    é necessária porque SystemParametersInfoW recebe um caminho de
    arquivo para definir o papel de parede.
    """

    ensure_temp_directory()

    timestamp = downloaded_image.candidate.timestamp.strftime("%Y%j%H%M")
    identificador = downloaded_image.sha256[:12]

    filename = f"{TEMP_IMAGE_PREFIX}{timestamp}_{identificador}.jpg"
    destino = TEMP_DIRECTORY / filename
    temporario = TEMP_DIRECTORY / f"{filename}.part"

    if destino.exists():
        return destino

    try:
        with temporario.open("wb") as arquivo:
            arquivo.write(downloaded_image.content)
            arquivo.flush()
            os.fsync(arquivo.fileno())

        os.replace(temporario, destino)

    finally:
        try:
            if temporario.exists():
                temporario.unlink()
        except OSError as erro:
            print(f"Não foi possível remover arquivo parcial: {erro}")

    return destino


def cleanup_temp_files(active_filename):
    """
    Remove imagens temporárias obsoletas da aplicação.

    Somente arquivos com o prefixo próprio da aplicação são removidos.
    O arquivo atualmente aplicado é preservado.
    """

    ensure_temp_directory()

    for caminho in TEMP_DIRECTORY.iterdir():

        if not caminho.is_file():
            continue

        if caminho.name == STATE_FILENAME:
            continue

        if caminho.name == active_filename:
            continue

        if not (
            caminho.name.startswith(TEMP_IMAGE_PREFIX)
            or caminho.name.endswith(".part")
            or caminho.name == "state.json.part"
        ):
            continue

        try:
            caminho.unlink()
            print(f"Temporário removido: {caminho.name}")

        except OSError as erro:
            print(f"Não foi possível remover {caminho.name}: {erro}")


# =============================================================================
# INTERFACE COM A API NATIVA DO WINDOWS
# =============================================================================

def change_wallpaper(WALLPAPER_PATH):
    """
    Altera o papel de parede utilizando SystemParametersInfoW.

    A função utiliza explicitamente a variante Unicode da API Win32,
    independentemente da arquitetura do processo.
    """

    if os.name != "nt":
        print("A alteração do wallpaper está disponível somente no Windows.")
        return False

    wallpaper_path = os.path.abspath(os.fspath(WALLPAPER_PATH))

    if not os.path.isfile(wallpaper_path):
        print(f"Arquivo inexistente: {wallpaper_path}")
        return False

    user32 = ctypes.WinDLL("user32", use_last_error=True)

    system_parameters_info = user32.SystemParametersInfoW

    system_parameters_info.argtypes = [
        ctypes.c_uint,
        ctypes.c_uint,
        ctypes.c_wchar_p,
        ctypes.c_uint,
    ]

    system_parameters_info.restype = ctypes.c_int

    ctypes.set_last_error(0)

    resultado = system_parameters_info(
        SPI_SETDESKWALLPAPER,
        0,
        wallpaper_path,
        SPIF_UPDATEINIFILE | SPIF_SENDCHANGE,
    )

    if not resultado:
        erro = ctypes.WinError(ctypes.get_last_error())
        print(f"Falha ao alterar o wallpaper: {erro}")
        return False

    return True


def get_current_wallpaper():
    """Consulta o caminho do wallpaper atualmente registrado no Windows."""

    if os.name != "nt":
        return None

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    system_parameters_info = user32.SystemParametersInfoW

    system_parameters_info.argtypes = [
        ctypes.c_uint,
        ctypes.c_uint,
        ctypes.c_wchar_p,
        ctypes.c_uint,
    ]

    system_parameters_info.restype = ctypes.c_int

    buffer = ctypes.create_unicode_buffer(32768)

    resultado = system_parameters_info(
        SPI_GETDESKWALLPAPER,
        len(buffer),
        buffer,
        0,
    )

    if not resultado:
        return None

    return Path(buffer.value) if buffer.value else None


# =============================================================================
# APLICAÇÃO E CONFIRMAÇÃO DA IMAGEM
# =============================================================================

def apply_downloaded_image(downloaded_image, previous_state=None):
    """
    Aplica uma imagem nova e atualiza o estado somente após sucesso.

    A imagem anterior permanece disponível caso a aplicação da nova
    imagem falhe. A limpeza ocorre somente depois da atualização do
    estado operacional.
    """

    timestamp = downloaded_image.candidate.timestamp.strftime("%Y%j%H%M")

    if (
        previous_state is not None
        and timestamp <= previous_state.timestamp
    ):
        print("Imagem ignorada: timestamp não é mais recente.")
        return previous_state

    caminho_imagem = create_temp_image(downloaded_image)

    if not change_wallpaper(caminho_imagem):
        print("Wallpaper anterior preservado.")
        return previous_state

    novo_estado = ApplicationState(
        timestamp=timestamp,
        filename=caminho_imagem.name,
        sha256=downloaded_image.sha256,
    )

    try:
        save_state(novo_estado)

    except OSError as erro:
        # O Windows já recebeu a nova imagem. Preservamos ambos os
        # arquivos para evitar apagar um arquivo ainda referenciado.
        print(
            "Wallpaper aplicado, mas não foi possível persistir "
            f"o estado: {erro}"
        )
        return novo_estado

    cleanup_temp_files(active_filename=caminho_imagem.name)

    agora = datetime.datetime.now().astimezone()

    print(
        f"{agora.isoformat(timespec='seconds')} "
        f"|| GOES: {timestamp}"
    )

    print(
        f"{agora.isoformat(timespec='seconds')} "
        f"-----> Wallpaper atualizado: {caminho_imagem.name}"
    )

    return novo_estado


# =============================================================================
# CICLO DE ATUALIZAÇÃO
# =============================================================================

def update_cycle(session=None):
    """
    Executa um ciclo completo de atualização.

    Sequência:
      1. Recuperar o estado anterior.
      2. Procurar uma imagem mais recente.
      3. Baixar e validar em memória.
      4. Materializar temporariamente.
      5. Aplicar pelo Windows.
      6. Persistir o estado e limpar temporários obsoletos.

    O wallpaper atual é preservado quando não existe uma imagem nova
    ou quando ocorre uma falha.
    """

    estado_anterior = load_state()

    timestamp_anterior = (
        estado_anterior.timestamp
        if estado_anterior is not None
        else None
    )

    imagem = find_latest_image(
        last_applied_timestamp=timestamp_anterior,
        session=session,
    )

    if imagem is None:
        print("Nenhuma imagem mais recente disponível. Wallpaper mantido.")
        return estado_anterior

    return apply_downloaded_image(
        imagem,
        previous_state=estado_anterior,
    )


# =============================================================================
# POLÍTICA DE RETRY E AGENDAMENTO
# =============================================================================

def retry_delay(attempt):
    """Retorna o intervalo de espera com backoff exponencial limitado."""

    indice = max(0, min(attempt, len(RETRY_DELAYS_SECONDS) - 1))
    return RETRY_DELAYS_SECONDS[indice]


def main():
    """
    Executa continuamente o mecanismo de atualização do wallpaper.

    O intervalo entre ciclos é medido com time.monotonic(), evitando
    deriva causada pelo tempo gasto em downloads e processamento.

    Falhas transitórias de comunicação acionam retry progressivo.
    O wallpaper atual não é removido durante as tentativas.
    """

    if os.name != "nt":
        raise RuntimeError(
            "geostationaryWallpaper requer Microsoft Windows."
        )

    ensure_temp_directory()

    estado = load_state()

    if estado is not None:
        caminho_ativo = TEMP_DIRECTORY / estado.filename

        # Se o arquivo registrado não corresponde mais ao wallpaper
        # do Windows, não o removemos automaticamente. A consulta
        # serve apenas para diagnóstico e recuperação conservadora.
        wallpaper_windows = get_current_wallpaper()

        if wallpaper_windows is not None:
            try:
                mesmo_arquivo = (
                    wallpaper_windows.resolve()
                    == caminho_ativo.resolve()
                )
            except OSError:
                mesmo_arquivo = False

            if not mesmo_arquivo:
                print(
                    "O wallpaper registrado pela aplicação difere "
                    "do caminho atualmente informado pelo Windows."
                )

    tentativa_retry = 0

    print("geostationaryWallpaper iniciado.")
    print(f"Diretório temporário: {TEMP_DIRECTORY}")
    print(
        f"Intervalo de atualização: "
        f"{INTERVALO_ATUALIZACAO} segundos."
    )

    try:
        while True:

            inicio_ciclo = time.monotonic()

            try:
                estado = update_cycle()
                tentativa_retry = 0

            except RetryableDownloadError as erro:
                espera = retry_delay(tentativa_retry)
                tentativa_retry += 1

                print(f"Falha transitória: {erro}")
                print(f"Nova tentativa em {espera} segundos.")

                time.sleep(espera)
                continue

            except (OSError, ValueError) as erro:
                espera = retry_delay(tentativa_retry)
                tentativa_retry += 1

                print(f"Falha operacional: {erro}")
                print(f"Nova tentativa em {espera} segundos.")

                time.sleep(espera)
                continue

            tempo_decorrido = time.monotonic() - inicio_ciclo

            tempo_espera = max(
                0,
                INTERVALO_ATUALIZACAO - tempo_decorrido,
            )

            time.sleep(tempo_espera)

    except KeyboardInterrupt:
        print("\nPrograma encerrado pelo usuário.")

    finally:
        # O arquivo de imagem ativo NÃO é removido no encerramento.
        # O Windows pode continuar utilizando seu caminho após o
        # término do processo Python.
        print("Encerramento concluído. Wallpaper temporário preservado.")


# =============================================================================
# PONTO DE ENTRADA
# =============================================================================

if __name__ == "__main__":
    main()
