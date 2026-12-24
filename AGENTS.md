# AGENTS.md — Geostationary Wallpaper

## 1. Objetivo e escopo

Aplicação Python para adquirir imagens meteorológicas GOES/NOAA e atualizar o wallpaper. Evoluir incrementalmente para aquisição Latest Only, TUI interativa e execução independente da interface em Windows, Ubuntu/GNOME e macOS. Não declarar funcionalidades planejadas como implementadas.

## 2. Antes de trabalhar

- Leia este documento e eventuais instruções mais específicas do diretório.
- Inspecione `git status --short --branch`, `git diff`, `git diff --cached`, histórico recente e arquivos relevantes.
- Preserve alterações locais e commits ainda não publicados. Não suponha que referências remotas estejam atualizadas.
- Identifique o interpretador e ambiente virtual reais; não modifique o Python global.
- Trabalhe em uma unidade lógica por vez. Informe objetivo, arquivos, riscos e critérios de aceitação antes de editar.

## 3. Convenções de código

- PEP 8, UTF-8, quatro espaços, limite preferencial de 88 caracteres.
- Identificadores em inglês; funções e módulos em `snake_case`, classes em `PascalCase`, constantes em `UPPER_SNAKE_CASE`.
- Comentários e docstrings em português brasileiro; docstrings no padrão Google quando úteis. Documente unidades, hipóteses, exceções e efeitos colaterais relevantes.
- Utilize cabeçalhos de módulo com finalidade e responsabilidades. Separe grandes blocos lógicos com comentários consistentes; não crie seções vazias nem comente instruções óbvias.
- Prefira funções coesas, type hints, `pathlib`, exceções específicas e dependências justificadas. Evite abstrações prematuras.
- Não invente datas, autores ou versões. Use Git para rastreabilidade; preserve o legado até decisão explícita sobre sua remoção.

Exemplo de organização:

```python
"""Aquisição segura de imagens meteorológicas.

Responsabilidades:
    Gerenciar transferências HTTP e validar arquivos recebidos.
"""

# =============================================================================
# IMPORTAÇÕES
# =============================================================================

# =============================================================================
# CONSTANTES
# =============================================================================

# =============================================================================
# LÓGICA DE AQUISIÇÃO
# =============================================================================
```

## 4. Arquitetura e decisões propostas

A base atual está em `geostationary.py`; `geostationary_old.py` é legado. Preserve a execução existente durante a migração. Extraia responsabilidades conforme necessário, sem criar módulos vazios.

- Núcleo independente da TUI: aquisição, validação, cache, estado, agendamento e backends de wallpaper.
- Textual como candidato principal para TUI híbrida (dashboard e instrumentação); CLI e modo headless devem compartilhar o núcleo.
- TOML para configuração persistente; avaliar biblioteca de escrita quando necessária.
- Python 3.12 como mínimo proposto, sujeito à validação; o código atual declara Python >= 3.11. Não elevar o requisito silenciosamente.
- Manter inicialmente GOES19/ABI/FD/GEOCOLOR, 5424x5424 e intervalo de 600 s; permitir configuração posteriormente.
- Preservar `requests` e Pillow; avaliar pytest, Ruff e platformdirs. Declarar dependências e versões compatíveis antes de introduzi-las.
- Validar suporte real a cada plataforma; testes com mocks não comprovam integração gráfica.

## 5. Aquisição, segurança e integridade

- Latest Only é o objetivo: buscar somente a imagem válida mais recente, sem preencher automaticamente o histórico. Verificar suporte real a ETag, Last-Modified e GET condicional antes de depender deles.
- Preservar streaming, timeouts, TLS, arquivo temporário e publicação atômica com `os.replace()`; limitar tamanho e tentativas de download.
- Validar formato, dimensões e decodificação completa; `Image.verify()` isoladamente não garante que um JPEG possa ser decodificado.
- Distinguir imagem adquirida, validada e aplicada. Não reaplicar conteúdo idêntico sem solicitação explícita nem regredir para imagem mais antiga por falha do backend.
- Preservar wallpaper anterior em falhas; limpar cache somente após confirmação de aplicação e somente arquivos comprovadamente gerenciados pelo programa. Não excluir imagens de terceiros.
- Retenção proposta: imagem aplicada e anterior, além de temporários durante aquisição. Separar cache, configuração, estado e logs do diretório de trabalho.
- Usar UTC consciente de fuso para observações e relógio monotônico para intervalos. Não confundir horário HTTP com aquisição científica. Evitar ciclos sobrepostos e rajadas após suspensão.
- TUI responsiva durante operações de rede e disco. Não habilitar inicialização automática sem autorização.

## 6. Testes e validação

- Antes de refatorar, criar testes de caracterização. Registrar defeitos conhecidos sem consolidá-los como comportamento desejado.
- Usar diretórios temporários, imagens sintéticas, relógios controlados e mocks HTTP/OS. Não alterar wallpaper real nem excluir imagens reais em testes automatizados.
- Cobrir datas UTC, virada de ano, anos bissextos, URLs, cache, HTTP 304/404, timeout, JPEG truncado, falhas de aplicação e agendamento.
- Separar testes unitários, integração com rede e integração gráfica real. Executar estes últimos somente em condições autorizadas.
- Após cada mudança, revisar diff e executar testes e verificadores pertinentes. Informar resultados reais, inclusive falhas, testes ignorados e limitações.
- Comandos atuais: `python geostationary.py` (execução real, não usar como teste inofensivo) e `python -m pip check`. Após configuração das ferramentas: `python -m pytest`, `python -m ruff check .` e `python -m ruff format --check .`.

## 7. Git e GitHub Desktop

O usuário realiza os commits manualmente no GitHub Desktop. Não executar staging, commit, push, reset, clean, rebase, stash ou operações destrutivas automaticamente. Não trocar ou criar branches sem autorização específica.

Preferir branches curtas e commits pequenos. Separar documentação, testes, refatorações, correções e funcionalidades quando independentes. Não incluir alterações preexistentes do usuário como trabalho próprio.

Após cada unidade implementada, informar branch, arquivos incluídos/excluídos, testes e limitações. Fornecer dois blocos copiáveis separados:

- **Summary:** Conventional Commits em inglês, verbo no imperativo, escopo quando útil, sem ponto final; preferencialmente até 50 caracteres, sem sacrificar clareza.
- **Description:** inglês técnico, explicar o que mudou e por quê; incluir validação somente quando efetivamente realizada. Preferir linhas de aproximadamente 72 caracteres.

Basear ambos no diff real. Aguardar o registro do commit antes de iniciar outra unidade independente, salvo autorização explícita.

## 8. Documentação e roadmap

Ordem inicial: governança e testes; integridade e segurança; modularização; Latest Only; configuração e estado; scheduler/CLI; protótipo TUI; integração; backends multiplataforma; processamento; distribuição e documentação.

Manter README público atraente, preferencialmente bilíngue, com instalação, uso, atalhos, configuração, arquitetura, capturas reais, compatibilidade comprovada, créditos NOAA e roadmap. Não inventar badges, resultados, licença ou associação oficial. A licença depende de escolha do usuário. Avaliar SemVer e centralizar a versão antes de formalizar releases.

## 9. Critério de conclusão

Entregar mudança coerente, diff revisado, validação proporcional, documentação atualizada e mensagens de commit. Explicitar decisões, riscos, pendências e resultados não verificados. Não avançar silenciosamente para outro ciclo.
