
# ===========================================================================
# geostationary.py
#
# Projeto: geostationaryWallpaper
# Última revisão: 2026-12-23
#
# Objetivo:
#   Realizar o download periódico de imagens meteorológicas Full Disk
#   dos satélites geoestacionários GOES, disponibilizadas pela NOAA,
#   e utilizá-las como papel de parede do Windows.
#
# Compatibilidade:
#   Python >= 3.11
#   Microsoft Windows
#
# Dependências externas:
#   requests
#   Pillow
#
# Política de preservação do código legado:
#   As implementações anteriores são mantidas como comentários para
#   documentação histórica, comparação técnica e rastreabilidade
#   das modificações realizadas durante a evolução do projeto.
# ===========================================================================


# Imports legados
# import os
# import datetime
# import time
# import requests
# import struct
# import ctypes
# from PIL import Image


# ---------------------------------------------------------------------------
# Dependências do projeto
# Revisão: 2026-12-23
#
# Organização dos imports conforme PEP 8:
#   1. Módulos da biblioteca padrão do Python.
#   2. Pacotes externos instalados via pip.
#
# Remoção do módulo struct, anteriormente utilizado para determinar
# a arquitetura do processo, informação que não é necessária para
# a seleção da variante Unicode da API Win32.
# ---------------------------------------------------------------------------

import ctypes
import datetime
import os
import time

import requests
from PIL import Image


# Listar Array
def imprimir(array):
    for iten in array: print(iten)


# Data agora
# def fdatahora(delay = 20): # Retorna 'YYYYdddHHmm'
    # agoraGOES = datetime.datetime.utcnow() - datetime.timedelta(minutes = delay)
    # ano = agoraGOES.timetuple().tm_year
    # diaAno = agoraGOES.timetuple().tm_yday
    # if diaAno < 10:
        # diaAno = '00' + str(diaAno)
    # elif diaAno < 100:
        # diaAno = '0' + str(diaAno)
    # hora = agoraGOES.timetuple().tm_hour
    # if hora == 0:
        # hora = '00'
    # elif hora > 0 and hora < 10:
        # hora = '0' + str(hora)
    # minuto = agoraGOES.timetuple().tm_min
    # minutoGOES = minuto - (minuto%10)
    # if minutoGOES == 0:
        # minutoGOES = '00'
    # elif minutoGOES > 0 and minutoGOES < 10:
        # minutoGOES = '0' + str(minutoGOES)
    # datahora = str(ano) + str(diaAno) + str(hora) + str(minutoGOES)

    # return datahora


# ---------------------------------------------------------------------------
# Função: fdatahora
# Revisão: 2026-12-23
#
# Objetivo:
#   Gerar o identificador temporal utilizado na nomenclatura dos arquivos
#   de imagens dos satélites GOES disponibilizados pela NOAA.
#
# Formato de saída:
#   YYYYDDDHHmm
#   YYYY : ano com quatro dígitos;
#   DDD  : dia ordinal do ano (001–365 ou 001–366 em anos bissextos);
#   HH   : hora em UTC (00–23);
#   mm   : minuto truncado para o múltiplo de 10 imediatamente inferior.
#
# Motivos técnicos da revisão:
#   1. Substituição de datetime.datetime.utcnow(), depreciado desde o
#      Python 3.12, por datetime.datetime.now(datetime.UTC).
#
#   2. Utilização de objetos datetime conscientes do fuso horário
#      (timezone-aware), garantindo a representação explícita em UTC
#      e evitando ambiguidades relacionadas ao horário local.
#
#   3. Substituição da formatação manual dos componentes temporais pelo
#      método strftime('%Y%j%H%M'), que realiza automaticamente o
#      preenchimento com zeros à esquerda.
#
#   4. Simplificação do truncamento dos minutos mediante divisão inteira,
#      preservando a resolução temporal nominal de 10 minutos das
#      imagens Full Disk do instrumento ABI.
#
#   5. Normalização explícita dos segundos e microssegundos para zero.
#
#   6. Preservação do tratamento automático de anos bissextos e das
#      transições entre horas, dias, meses e anos.
#
#   7. Redução da complexidade ciclomática, eliminação de condicionais
#      redundantes e melhoria da legibilidade e da manutenibilidade.
#
# Compatibilidade:
#   Python >= 3.11, devido à utilização da constante datetime.UTC.
#   Preserva a assinatura, o atraso padrão e o formato de retorno da
#   implementação original, sem introduzir dependências externas.
#
# Observação:
#   O parâmetro delay, expresso em minutos, representa um atraso
#   estimado para compensar a aquisição, o processamento e a publicação
#   das imagens pela NOAA. Esse atraso não garante que o arquivo
#   correspondente já esteja disponível no servidor.
# ---------------------------------------------------------------------------
def fdatahora(delay=20):
    agoraGOES = (
        datetime.datetime.now(datetime.UTC)
        - datetime.timedelta(minutes=delay)
    )

    agoraGOES = agoraGOES.replace(
        minute=(agoraGOES.minute // 10) * 10,
        second=0,
        microsecond=0
    )

    return agoraGOES.strftime('%Y%j%H%M')


def entrada_horas():
    entrada = 1 #input('Baixar arquivo de quantas horas atras? ')
    if entrada == '':
        horas = 1/3
    else:
        horas = int(entrada)
    return horas


# Data Lista das ultimas H horas
def fdeltas(horas = 2): # Retorna lista de deltas
    deltas = []
    for delta in range(int(horas*60+20), 10, -10):
        deltas.append(delta)
    #for delta in deltas:
    #    print(fdatahora(delta))
    return deltas


# Arquivo GOES
# def fdownload_file(delay = 20): # Retorna nome do arquivo
    # return fdatahora(delay) + '_GOES19-ABI-FD-GEOCOLOR-5424x5424.jpg'

# def furl(nome_arquivo, delay = 20): # Retorna o URL do arquivo a ser baixado
    # url_directory = 'https://cdn.star.nesdis.noaa.gov/GOES19/ABI/FD/GEOCOLOR/'
    # return url_directory + nome_arquivo


# ---------------------------------------------------------------------------
# Configuração histórica anterior à migração para o GOES-19:
#
# def fdownload_file(delay = 20):
#     return fdatahora(delay) + '_GOES16-ABI-FD-GEOCOLOR-5424x5424.jpg'
#
# def furl(nome_arquivo, delay = 20):
#     url_directory = 'https://cdn.star.nesdis.noaa.gov/GOES16/ABI/FD/GEOCOLOR/'
#     return url_directory + nome_arquivo
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Configuração da fonte de imagens GOES/NOAA
# Revisão: 2026-12-23
#
# O GOES-19 substituiu operacionalmente o GOES-16 como GOES-East
# em 2025-04-07.
#
# A centralização dos parâmetros do satélite, instrumento, cobertura,
# produto e resolução evita inconsistências entre a nomenclatura dos
# arquivos e o endereço utilizado para download.
#
# Uma futura substituição do satélite poderá ser realizada alterando
# apenas a constante GOES_SATELLITE, desde que o novo satélite preserve
# a mesma estrutura de diretórios e nomenclatura de produtos.
# ---------------------------------------------------------------------------

GOES_SATELLITE = 'GOES19'
GOES_INSTRUMENT = 'ABI'
GOES_SECTOR = 'FD'
GOES_PRODUCT = 'GEOCOLOR'
GOES_RESOLUTION = '5424x5424'
GOES_BASE_URL = 'https://cdn.star.nesdis.noaa.gov'


def fdownload_file(delay=20):
    """Retorna o nome do arquivo GOES correspondente ao instante solicitado."""
    return (
        f'{fdatahora(delay)}_'
        f'{GOES_SATELLITE}-'
        f'{GOES_INSTRUMENT}-'
        f'{GOES_SECTOR}-'
        f'{GOES_PRODUCT}-'
        f'{GOES_RESOLUTION}.jpg'
    )


def furl(nome_arquivo, delay=20):
    """Retorna a URL completa do arquivo GOES."""
    return (
        f'{GOES_BASE_URL}/'
        f'{GOES_SATELLITE}/'
        f'{GOES_INSTRUMENT}/'
        f'{GOES_SECTOR}/'
        f'{GOES_PRODUCT}/'
        f'{nome_arquivo}'
    )


# Verifica se o arquivo já existe
def fexiste(nome_arquivo): # Retorna True ou False, entra o nome de um arquivo
    existe = False
    arquivos = flistapasta()
    for arquivo in arquivos:
        if nome_arquivo == arquivo:
            existe = True
            if existe:
                print(nome_arquivo + ' já existe')
    return existe


# Download
# def fdownload(nome, url, existe):
    # if existe == False:
        # r = requests.get(url)
        # if r.status_code == 200:
            # open(nome, 'wb').write(r.content)
            # print('Baixado o arquivo ' + nome)
        # elif r.status_code == 404:
            # print('Erro 404 - Arquivo não encontrado: ' + nome)
        # else:
            # print('Erro desconhecido')


# ---------------------------------------------------------------------------
# Função: fdownload
# Revisão: 2026-12-23
#
# Motivos técnicos da revisão:
#   1. Definição de timeout de conexão e leitura HTTP, evitando bloqueios
#      indefinidos durante falhas de comunicação.
#
#   2. Tratamento explícito das exceções de rede e de entrada/saída.
#
#   3. Distinção entre arquivos indisponíveis (HTTP 404) e outros erros
#      retornados pelo servidor.
#
#   4. Gravação inicial em arquivo temporário com extensão .part,
#      evitando que downloads incompletos sejam tratados como válidos.
#
#   5. Validação da integridade estrutural da imagem utilizando Pillow.
#
#   6. Utilização de os.replace() para publicação atômica do arquivo
#      validado no diretório de destino.
#
#   7. Retorno booleano indicando o sucesso ou a falha da operação.
# ---------------------------------------------------------------------------
def fdownload(nome, url, existe):
    """Baixa e valida uma imagem GOES, retornando o estado da operação."""

    if existe:
        return True

    arquivo_temporario = nome + '.part'

    try:
        with requests.get(
            url,
            timeout=(10, 60),
            stream=True
        ) as resposta:

            if resposta.status_code == 404:
                print(f'Erro 404 - Arquivo não encontrado: {nome}')
                return False

            resposta.raise_for_status()

            with open(arquivo_temporario, 'wb') as arquivo:
                for bloco in resposta.iter_content(chunk_size=65536):
                    if bloco:
                        arquivo.write(bloco)

        with Image.open(arquivo_temporario) as imagem:
            imagem.verify()

        os.replace(arquivo_temporario, nome)

        print(f'Baixado e validado: {nome}')
        return True

    except requests.exceptions.RequestException as erro:
        print(f'Erro de comunicação HTTP: {erro}')
        return False

    except (OSError, ValueError, SyntaxError) as erro:
        print(f'Erro de gravação ou validação da imagem: {erro}')
        return False

    finally:
        try:
            if os.path.exists(arquivo_temporario):
                os.remove(arquivo_temporario)
        except OSError as erro:
            print(f'Erro ao remover arquivo temporário: {erro}')


# Arquivos da Pasta
# def flistapasta(mostrar = False): # Retorna lista de arquivos da pasta
    # entries = os.listdir()
    # entries.sort()
    # """ print(os.path.basename(__file__))
    # print(os.path.dirname(__file__))
    # print(__file__) """
    # arquivos = entries.copy()
    # arquivos.remove(os.path.basename(__file__))
    # if mostrar == True: imprimir(arquivos)
    # return arquivos


# ---------------------------------------------------------------------------
# Função: flistapasta
# Revisão: 2026-12-23
#
# Motivos técnicos da revisão:
#   1. Eliminação da chamada list.remove(), que poderia gerar ValueError
#      caso o script não estivesse presente no diretório de trabalho.
#
#   2. Exclusão de diretórios da listagem de arquivos.
#
#   3. Preservação da ordenação lexicográfica, compatível com a
#      nomenclatura cronológica YYYYDDDHHmm dos arquivos GOES.
#
#   4. Simplificação da implementação e eliminação de cópias
#      desnecessárias da lista.
# ---------------------------------------------------------------------------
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


# Arquivos da Pasta que começam com data
# def flistapasta_Filter():
    # entries = flistapasta()
    # nome_do_arquivo = [iten for iten in entries if iten[0:11].isnumeric() == True]
    # return nome_do_arquivo


# ---------------------------------------------------------------------------
# Função: flistapasta_Filter
# Revisão: 2026-12-23
#
# Motivos técnicos da revisão:
#   1. Substituição da filtragem genérica baseada exclusivamente nos
#      primeiros 11 caracteres numéricos do nome do arquivo.
#
#   2. Verificação do sufixo completo correspondente à configuração
#      atual do satélite, instrumento, cobertura, produto e resolução.
#
#   3. Prevenção da seleção ou exclusão acidental de arquivos que
#      não correspondem ao padrão de nomenclatura do produto GOES.
#
#   4. Exclusão implícita de arquivos temporários e downloads parciais.
#
#   5. Preservação da ordenação cronológica dos arquivos.
#
# Observação:
#   Arquivos pertencentes a outros satélites, produtos ou resoluções
#   não serão selecionados nem removidos automaticamente.
#   Isso inclui as imagens legadas do GOES-16.
# ---------------------------------------------------------------------------
def flistapasta_Filter():
    """Retorna somente os arquivos correspondentes ao produto GOES atual."""

    sufixo = (
        f'_{GOES_SATELLITE}-'
        f'{GOES_INSTRUMENT}-'
        f'{GOES_SECTOR}-'
        f'{GOES_PRODUCT}-'
        f'{GOES_RESOLUTION}.jpg'
    )

    return [
        nome
        for nome in flistapasta()
        if nome.endswith(sufixo)
        and len(nome) == 11 + len(sufixo)
        and nome[:11].isascii()
        and nome[:11].isdigit()
    ]


# ---------------------------------------------------------------------------
# Implementações legadas da interface com a API Win32.
#
# As funções abaixo foram substituídas pela implementação atualizada
# de change_wallpaper(), que utiliza diretamente a variante Unicode
# da função SystemParametersInfo.
# ---------------------------------------------------------------------------

# def is_64_windows():
    # """Find out how many bits is OS. """
    # return struct.calcsize('P') * 8 == 64


# def get_sys_parameters_info():
    # """Based on if this is 32bit or 64bit returns correct version of SystemParametersInfo function. """
    # return ctypes.windll.user32.SystemParametersInfoW if is_64_windows() \
        # else ctypes.windll.user32.SystemParametersInfoA


# def change_wallpaper(WALLPAPER_PATH):
    # SPI_SETDESKWALLPAPER = 20
    # sys_parameters_info = get_sys_parameters_info()
    # r = sys_parameters_info(SPI_SETDESKWALLPAPER, 0, WALLPAPER_PATH, 3)

    # When the SPI_SETDESKWALLPAPER flag is used, SystemParametersInfo returns TRUE unless there is an error (like when the specified file doesn't exist).
    # if not r:
        # print(ctypes.WinError())


# ---------------------------------------------------------------------------
# Função: change_wallpaper
# Revisão: 2026-12-23
#
# Motivos técnicos da revisão:
#   1. Utilização direta da versão Unicode (SystemParametersInfoW)
#      da API Win32, independentemente da arquitetura de 32 ou 64 bits.
#
#   2. Eliminação da associação incorreta entre a arquitetura do
#      processo e as variantes ANSI (A) e Unicode (W) da API.
#
#   3. Definição explícita dos tipos dos argumentos e do retorno
#      da função nativa por meio de ctypes.
#
#   4. Substituição dos valores numéricos literais por constantes
#      identificadas semanticamente.
#
#   5. Captura adequada dos códigos de erro da API do Windows.
#
#   6. Retorno booleano indicando o sucesso ou a falha da operação.
#
# Constantes da API Win32:
#   SPI_SETDESKWALLPAPER:
#       Solicita a alteração do papel de parede da área de trabalho.
#
#   SPIF_UPDATEINIFILE:
#       Solicita a atualização das configurações persistentes do usuário.
#
#   SPIF_SENDCHANGE:
#       Notifica as aplicações sobre a alteração das configurações.
#
# Compatibilidade:
#   Microsoft Windows, em processos de 32 ou 64 bits.
#   Suporte a caminhos contendo caracteres Unicode.
# ---------------------------------------------------------------------------
def change_wallpaper(WALLPAPER_PATH):
    """Altera o papel de parede do Windows utilizando a API Win32."""

    SPI_SETDESKWALLPAPER = 0x0014
    SPIF_UPDATEINIFILE = 0x0001
    SPIF_SENDCHANGE = 0x0002

    WALLPAPER_PATH = os.path.abspath(WALLPAPER_PATH)

    if not os.path.isfile(WALLPAPER_PATH):
        print(f'Arquivo inexistente: {WALLPAPER_PATH}')
        return False

    user32 = ctypes.WinDLL('user32', use_last_error=True)

    system_parameters_info = user32.SystemParametersInfoW

    system_parameters_info.argtypes = [
        ctypes.c_uint,
        ctypes.c_uint,
        ctypes.c_wchar_p,
        ctypes.c_uint
    ]

    system_parameters_info.restype = ctypes.c_int

    ctypes.set_last_error(0)

    resultado = system_parameters_info(
        SPI_SETDESKWALLPAPER,
        0,
        WALLPAPER_PATH,
        SPIF_UPDATEINIFILE | SPIF_SENDCHANGE
    )

    if not resultado:
        print(ctypes.WinError(ctypes.get_last_error()))
        return False

    return True


# ---------------------------------------------------------------------------
# Implementação legada da função mudar_Wallpaper.
#
# Preservada para documentação histórica, incluindo o caminho absoluto
# anteriormente utilizado e os experimentos de redimensionamento.
# ---------------------------------------------------------------------------

# def mudar_Wallpaper():
    # CAMINHO = r"C:\Users\Guterman Junior\Pictures\WallpaperGOES"
    # Nome = flistapasta_Filter()[-1]
    # WALLPAPER_PATH = CAMINHO + "\\" + Nome
    # image = Image.open(WALLPAPER_PATH)

    # Diminuição de resolução para ajuste de tela no Windows 10
    # new_image = image.resize((1080,1080))
    # new_image.save('TEMP\\1080x1080_' + Nome)
    # WALLPAPER_PATH = r'C:\Users\Guterman Junior\Pictures\WallpaperGOES\TEMP\\1080x1080_' + str(Nome)

    #time.sleep(3)
    # change_wallpaper(WALLPAPER_PATH)
    # print(str(datetime.datetime.now()) + ' || Esperado GOES: ' + fdatahora() + ' || Formato de agora: ' + fdatahora(3*60))
    # print(str(datetime.datetime.now()) + ' -----> Wallpaper atualizado para o arquivo ' + Nome)


# ---------------------------------------------------------------------------
# Função: mudar_Wallpaper
# Revisão: 2026-12-23
#
# Motivos técnicos da revisão:
#   1. Verificação da existência de imagens antes do acesso aos
#      elementos da lista, prevenindo IndexError.
#
#   2. Eliminação do caminho absoluto dependente do nome do usuário
#      e da estrutura de diretórios de uma instalação específica.
#
#   3. Utilização do caminho absoluto calculado dinamicamente.
#
#   4. Validação da imagem antes de sua aplicação como wallpaper.
#
#   5. Tentativa de utilização de imagens anteriores caso a imagem
#      mais recente esteja corrompida ou indisponível.
#
#   6. Preservação do wallpaper atual caso nenhuma imagem válida
#      possa ser aplicada.
#
#   7. Registro do sucesso somente após confirmação da API do Windows.
#
#   8. Retorno do nome do arquivo aplicado, permitindo que a rotina
#      de limpeza preserve a imagem utilizada pelo sistema.
#
#   9. Registro temporal em formato ISO 8601, incluindo o deslocamento
#      do fuso horário local em relação ao UTC.
#
# Observação:
#   A função não redimensiona nem modifica a imagem original.
#   Os experimentos legados de redimensionamento foram preservados
#   exclusivamente como comentários na implementação anterior.
# ---------------------------------------------------------------------------
def mudar_Wallpaper():
    """Aplica a imagem GOES válida mais recente como wallpaper."""

    arquivos = flistapasta_Filter()

    if not arquivos:
        print('Nenhuma imagem disponível. Wallpaper mantido.')
        return None

    for Nome in reversed(arquivos):

        WALLPAPER_PATH = os.path.abspath(Nome)

        try:
            with Image.open(WALLPAPER_PATH) as imagem:
                imagem.verify()

        except (OSError, ValueError, SyntaxError) as erro:
            print(f'Imagem inválida: {Nome} | {erro}')
            continue

        if change_wallpaper(WALLPAPER_PATH):

            agora = datetime.datetime.now().astimezone()

            print(
                f'{agora.isoformat(timespec="seconds")} '
                f'|| Esperado GOES: {fdatahora()}'
            )

            print(
                f'{agora.isoformat(timespec="seconds")} '
                f'-----> Wallpaper atualizado para o arquivo {Nome}'
            )

            return Nome

    print('Nenhuma imagem pôde ser aplicada. Wallpaper mantido.')
    return None


# ---------------------------------------------------------------------------
# Implementação legada da função fremove_old_files.
# ---------------------------------------------------------------------------

# def fremove_old_files():
    # arquivos_pasta = flistapasta_Filter()
    # deltas = fdeltas(entrada_horas())
    # ultimos_arquivos = []
    # for delta in deltas:
        # nome = fdownload_file(delta)
        # ultimos_arquivos.append(nome)
    # #imprimir(ultimos_arquivos)
    # arquivos_apagar = []
    # for arquivo in arquivos_pasta:
        # if arquivo not in ultimos_arquivos:
            # arquivos_apagar.append(arquivo)
    # #imprimir(arquivos_apagar)

    # for arquivo_a_deletar in arquivos_apagar:
        # if os.path.exists(arquivo_a_deletar):
            # os.remove(arquivo_a_deletar)
        # else:
            # print(f"Não foi possível apagar o {arquivo_a_deletar}")


# ---------------------------------------------------------------------------
# Função: fremove_old_files
# Revisão: 2026-12-23
#
# Motivos técnicos da revisão:
#   1. Preservação explícita da imagem aplicada como wallpaper,
#      independentemente de sua idade.
#
#   2. Utilização de conjuntos (set) para melhorar a eficiência das
#      operações de verificação de pertencimento.
#
#   3. Restrição da exclusão aos arquivos reconhecidos pela função
#      flistapasta_Filter().
#
#   4. Tratamento individual de erros de exclusão, evitando que
#      problemas de permissão ou acesso encerrem o programa.
#
#   5. Interrupção da limpeza quando não houver confirmação de uma
#      imagem aplicada com sucesso.
#
# Política de retenção:
#   A janela temporal de retenção continua sendo determinada pelas
#   funções entrada_horas() e fdeltas(), preservando o comportamento
#   operacional da implementação original.
#
#   A imagem efetivamente aplicada como wallpaper constitui uma
#   exceção à política temporal e deverá ser preservada.
#
# Observação:
#   A exclusão é definitiva, realizada por os.remove(), sem envio
#   dos arquivos para a Lixeira do Windows.
# ---------------------------------------------------------------------------
def fremove_old_files(arquivo_preservado=None):
    """Remove imagens antigas, preservando o wallpaper aplicado."""

    if arquivo_preservado is None:
        print('Limpeza suspensa: nenhum wallpaper confirmado.')
        return

    arquivos_pasta = flistapasta_Filter()

    deltas = fdeltas(entrada_horas())

    ultimos_arquivos = {
        fdownload_file(delta)
        for delta in deltas
    }

    ultimos_arquivos.add(arquivo_preservado)

    for arquivo in arquivos_pasta:

        if arquivo not in ultimos_arquivos:

            try:
                os.remove(arquivo)
                print(f'Arquivo antigo removido: {arquivo}')

            except OSError as erro:
                print(f'Não foi possível remover {arquivo}: {erro}')


# ---------------------------------------------------------------------------
# Implementação legada da função main.
# ---------------------------------------------------------------------------

# def main():
    # while True:
        # deltas = fdeltas(entrada_horas())
        # for delta in deltas:
            # nome = fdownload_file(delta)
            # url = furl(nome)
            # fdownload(nome, url, fexiste(nome))
        # fremove_old_files()
        # mudar_Wallpaper()
        # time.sleep(1*60*10)
        # #input('Ok?') # hold final

# main()


# ---------------------------------------------------------------------------
# Função: main
# Revisão: 2026-12-23
#
# Motivos técnicos da revisão:
#   1. Reorganização da sequência de operações:
#      download -> validação -> aplicação -> limpeza.
#
#   2. Preservação dos arquivos existentes quando não for possível
#      aplicar uma imagem válida como wallpaper.
#
#   3. Centralização do intervalo de atualização em uma constante.
#
#   4. Utilização de time.monotonic() para compensar o tempo gasto
#      no processamento e nos downloads, reduzindo a deriva temporal
#      entre os ciclos de atualização.
#
#   5. Tratamento de KeyboardInterrupt para encerramento controlado
#      mediante Ctrl+C.
#
#   6. Utilização da cláusula if __name__ == '__main__', permitindo
#      importar o módulo em testes automatizados sem iniciar
#      automaticamente o ciclo infinito de execução.
#
# Considerações temporais:
#   O relógio monotônico é utilizado exclusivamente para medir
#   intervalos de tempo, não sendo afetado por alterações manuais
#   do relógio civil ou por correções de horário do sistema.
#
#   O relógio UTC continua sendo utilizado pela função fdatahora()
#   para determinar os identificadores temporais das imagens GOES.
#
#   Caso o processamento ultrapasse o intervalo de atualização,
#   o próximo ciclo será iniciado sem espera adicional.
#
# Intervalo nominal:
#   600 segundos (10 minutos).
# ---------------------------------------------------------------------------

INTERVALO_ATUALIZACAO = 10 * 60


def main():
    """Executa continuamente o ciclo de atualização do wallpaper."""

    try:
        while True:

            inicio_ciclo = time.monotonic()

            deltas = fdeltas(entrada_horas())

            for delta in deltas:
                nome = fdownload_file(delta)
                url = furl(nome)

                fdownload(nome, url, fexiste(nome))

            arquivo_aplicado = mudar_Wallpaper()

            fremove_old_files(arquivo_aplicado)

            tempo_decorrido = time.monotonic() - inicio_ciclo

            tempo_espera = max(
                0,
                INTERVALO_ATUALIZACAO - tempo_decorrido
            )

            time.sleep(tempo_espera)

    except KeyboardInterrupt:
        print('\nPrograma encerrado pelo usuário.')


# ---------------------------------------------------------------------------
# Ponto de entrada do programa
# Revisão: 2026-12-23
#
# A execução de main() ocorre somente quando este arquivo é executado
# diretamente pelo interpretador Python.
#
# A importação do módulo por outros scripts ou ferramentas de teste
# não inicia automaticamente o ciclo de aquisição de imagens.
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    main()
