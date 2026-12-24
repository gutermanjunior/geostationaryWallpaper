# geostationaryWallpaper • GOES-19

Papel de parede meteorológico para Windows com painel interativo, busca em UTC e recuperação de falhas. Usa requests, Pillow e as APIs nativas do Windows. Sem GUI, serviço, bandeja ou inicialização automática.

## Primeiro uso

Extraia o ZIP em uma pasta nova. Abra o PowerShell na pasta que contém geostationary.py. Com Python 3.12 ou superior instalado, execute os comandos abaixo. A versão de validação foi 3.14.10 no Windows.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe geostationary.py --demo
```

O painel em modo DEMO usa valores ilustrativos e dispensa rede. Saia com Q.
Para consultar a NOAA e validar o JPEG sem aplicar, use o primeiro comando abaixo.
O segundo inicia o painel ao vivo e **altera o papel de parede**.

```powershell
.\.venv\Scripts\python.exe geostationary.py --dry-run --once
.\.venv\Scripts\python.exe geostationary.py
```

O modo de simulação respeita o último horário registrado e pode terminar sem download.
O primeiro ciclo ao vivo começa imediatamente. A imagem continua aplicada ao sair.

| Tecla | Efeito |
|---|---|
| R | Solicita outra consulta, respeitando a pausa e a espera de retry |
| P | Pausa ou retoma o agendamento após a operação em curso |
| D | Alterna horário observado e SHA-256 do candidato validado |
| Q | Encerra após a operação pendente. Uma leitura de rede pode levar até o timeout |

Recomenda-se terminal com pelo menos 80 colunas e 24 linhas. Use --plain para saída linear, inclusive em console incompatível. Ctrl+C interrompe o programa. A área de eventos fica apenas em memória.

## Opções

- --once executa um ciclo em modo linear. Sem --dry-run ou --demo pode alterar o wallpaper.
- --interval 600 define o período em segundos. É permitido de 60 a 86400.
- --config config.example.toml lê o arquivo indicado. Salve seus ajustes em config.local.toml e passe o caminho explicitamente. A linha de comando tem precedência.
- --demo e --dry-run são mutuamente exclusivos.
- Retornos de ciclo único são 0 para sucesso ou ausência de novidade, 1 para falha transitória e 2 para configuração ou falha bloqueante.

A execução direta funciona sem instalar o pacote. Para desenvolvimento, ative o ambiente virtual e use `python -m pip install -r requirements-dev.txt` seguido por `python -m pytest --cov`. A instalação editável opcional com `python -m pip install -e .` habilita `python -m geostationary_wallpaper` e `goes-wallpaper`.

## Arquivos e migração

A execução normal usa %TEMP%\geostationaryWallpaper para JPEGs e %LOCALAPPDATA%\geostationaryWallpaper para state.json e instance.lock. A pasta temporária pode ficar no SSD. Imagens históricas na raiz do repositório permanecem intactas. O estado válido da V2 é lido da pasta temporária quando ainda não há estado novo. Não execute as duas versões simultaneamente.

Para incorporar a uma cópia Git, mantenha .git e .venv. Compare com a base 0aba3c0 e retire da árvore ativa geostationary_old.py e os antigos testes test_cleanup.py, test_filesystem.py, test_main.py, test_naming.py e test_wallpaper.py. O ZIP já contém a árvore final. Extrair por cima de uma pasta existente deixa arquivos obsoletos. Preserve modificações próprias antes da migração.

Consulte [decisões e limites](docs/PROJECT_DIRECTION.md) e [validação](tests/README.md).

## English quick start

Windows, Python 3.12+. Install requirements.txt in a virtual environment. Run `python geostationary.py --demo` for an offline preview. Omit --demo to change your wallpaper. R refreshes, P pauses, D toggles details and Q exits. The program keeps a temporary JPEG for Windows.

Fonte das imagens • [NOAA/NESDIS/STAR](https://cdn.star.nesdis.noaa.gov/GOES19/ABI/FD/GEOCOLOR/). Projeto independente.
