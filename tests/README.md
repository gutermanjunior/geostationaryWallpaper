# Testes automatizados — geostationaryWallpaper

Copie esta pasta `tests/` para a raiz do repositório.

Na raiz do projeto, com o ambiente virtual ativado:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

Para relatório de cobertura:

```powershell
python -m pytest --cov=geostationary --cov-report=term-missing
```

Os testes simulam chamadas HTTP e a API Win32: não fazem downloads reais
nem alteram o papel de parede do Windows. Execute os comandos na raiz
do repositório.

A suíte caracteriza a implementação de `geostationary.py` fornecida
na conversa. Testes aprovados não substituem validação operacional
com a NOAA e no Windows real.
