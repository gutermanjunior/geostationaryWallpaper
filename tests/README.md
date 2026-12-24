# Validação no Windows

Na raiz, execute `python -m pytest --cov --cov-report=term-missing`.
Os testes usam JPEGs sintéticos, armazenamento isolado e substitutos para rede e desktop.
O teste de bloqueio utiliza a primitiva nativa do Windows. A integração offline atravessa
a CLI até a escrita do estado. Os testes anteriores da API removida estão no Git em 0aba3c0.

Para uma inspeção interativa sem rede, execute `python geostationary.py --demo`.
Verifique pausa, atualização após retomada, detalhes e saída. O teste de rede é manual
com `--dry-run --once`. Reserve a execução real para quando desejar trocar o wallpaper.
