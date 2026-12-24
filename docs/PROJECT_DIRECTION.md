# geostationaryWallpaper
## Direcionamento do projeto e roadmap técnico

**Documento:** PROJECT_DIRECTION.md  
**Projeto:** geostationaryWallpaper  
**Revisão:** 0.1  
**Data:** 24/12/2026  
**Status:** Em desenvolvimento

---

## 1. Visão do projeto

O geostationaryWallpaper é uma aplicação para Microsoft Windows destinada a obter periodicamente imagens meteorológicas Full Disk dos satélites geoestacionários GOES, disponibilizadas pela NOAA, e utilizá-las como papel de parede do sistema operacional.

O projeto evolui de um script de automação para uma aplicação Windows mais robusta, com gerenciamento próprio do ciclo de atualização, seleção temporal de imagens, armazenamento temporário, tratamento de falhas e integração com APIs nativas do Windows.

O objetivo é manter o papel de parede atualizado automaticamente, utilizando sempre a imagem válida mais recente disponível, sem substituir uma imagem mais nova por outra mais antiga.

## 2. Princípios de desenvolvimento

### 2.1. Integração nativa com Windows

Priorizar APIs nativas do Microsoft Windows para funcionalidades relacionadas ao sistema operacional.

Não introduzir softwares externos de terceiros para executar funções que possam ser implementadas diretamente pelo projeto.

### 2.2. Simplicidade operacional

Manter a aplicação leve, executável em segundo plano pelo próprio processo Python e sem exigir infraestrutura adicional.

### 2.3. Preservação do wallpaper

Uma falha de rede, download, validação ou aplicação não deve eliminar nem substituir o wallpaper atualmente funcional.

### 2.4. Seleção temporal

Selecionar a imagem válida mais recente disponibilizada pela NOAA.

Nunca substituir uma imagem aplicada por outra de timestamp anterior.

### 2.5. Armazenamento

Manter o conteúdo baixado e validado em memória RAM durante o processamento.

Utilizar armazenamento temporário somente quando necessário à integração com o Windows.

Não manter histórico permanente de imagens baixadas.

### 2.6. Tolerância a falhas

Implementar novas tentativas automáticas diante de falhas transitórias, utilizando backoff progressivo e limitado.

### 2.7. Evolução incremental

Cada funcionalidade deve ser implementada e testada independentemente, preservando o comportamento já validado.

---

## 3. Arquitetura operacional

O ciclo principal deverá seguir esta sequência:

1. Consultar o estado da última imagem aplicada.
2. Gerar candidatos temporais em ordem decrescente.
3. Consultar a disponibilidade dos arquivos na NOAA.
4. Baixar o candidato mais recente disponível.
5. Validar formato, dimensões e integridade.
6. Manter o conteúdo em memória RAM.
7. Materializar um arquivo temporário quando necessário.
8. Aplicar o wallpaper utilizando a API nativa do Windows.
9. Registrar o estado da aplicação.
10. Remover arquivos temporários obsoletos com segurança.
11. Aguardar o próximo ciclo.

## 4. Decisões arquiteturais estabelecidas

| Aspecto | Decisão |
|---|---|
| Plataforma | Microsoft Windows |
| Interface atual | TUI / terminal |
| GUI | Não implementar nesta fase |
| System Tray | Não implementar nesta fase |
| Integração Windows | APIs nativas |
| Seleção de imagem | Newest |
| Armazenamento | RAM durante processamento + arquivo temporário necessário |
| Histórico permanente | Não manter |
| Tratamento de falhas | Retry com backoff |
| Atualização | Intervalo configurável |
| Agendamento | Relógio monotônico |
| Dependências | Manter apenas as necessárias |

Não utilizar aplicativos externos para gerenciamento de wallpapers ou monitores.

## 5. Roadmap de funcionalidades

### Fase 1 — Robustez operacional

- [ ] Recuperar compatibilidade com as funções públicas anteriores.
- [ ] Corrigir as regressões identificadas pelos testes.
- [ ] Consolidar download e validação em memória.
- [ ] Garantir seleção da imagem mais recente.
- [ ] Implementar retry consistente.
- [ ] Garantir preservação do wallpaper anterior.
- [ ] Consolidar gerenciamento dos arquivos temporários.
- [ ] Validar execução contínua.

### Fase 2 — Gerenciamento do Windows

- [ ] Melhorar integração com o Windows.
- [ ] Avaliar inicialização automática com o Windows.
- [ ] Avaliar gerenciamento do processo e encerramento controlado.
- [ ] Melhorar diagnóstico de erros do sistema operacional.
- [ ] Avaliar configuração de wallpaper por monitor utilizando recursos nativos do Windows, sem softwares externos.

### Fase 3 — Configuração e controle

- [ ] Centralizar parâmetros operacionais.
- [ ] Permitir configuração do intervalo de atualização.
- [ ] Permitir configuração dos parâmetros de consulta NOAA.
- [ ] Melhorar mensagens e indicadores da TUI.
- [ ] Disponibilizar informações sobre a última atualização.
- [ ] Disponibilizar informações sobre tentativas e falhas.

### Fase 4 — Evolução da interface

A interface será aprimorada somente depois de estabilizadas as funcionalidades operacionais.

A direção inicial será manter uma TUI mais informativa, com apresentação de estado, histórico operacional limitado e indicadores de atualização.

GUI e System Tray permanecem fora do escopo desta fase.

## 6. Qualidade e testes

O projeto deverá manter testes automatizados com pytest.

Os testes devem contemplar:

- Funções temporais.
- Nomenclatura dos arquivos.
- Comunicação HTTP.
- Download e validação.
- Gerenciamento do sistema de arquivos.
- Seleção da imagem.
- Aplicação do wallpaper.
- Tratamento de falhas.
- Ciclo principal.
- Compatibilidade com Windows.

Critérios de qualidade:

- Nenhuma regressão funcional conhecida.
- Testes automatizados aprovados.
- Ruff check aprovado.
- Ruff format check aprovado.
- Verificação de sintaxe e importação.
- Testes específicos das funcionalidades Windows.

## 7. Estado atual do desenvolvimento

Em 24/12/2026:

- Projeto em desenvolvimento na branch `chore/baseline-hardening`.
- Python 3.14.10 no ambiente de desenvolvimento.
- Pytest configurado.
- Ruff instalado.
- Suíte inicial de 37 testes.
- Implementação de download e validação em memória introduzida.
- Integração com `SystemParametersInfoW` implementada.
- Persistência de estado operacional em JSON implementada.
- Arquivos temporários utilizados para compatibilidade com a API de wallpaper do Windows.

Última execução registrada:

- 27 testes aprovados.
- 10 testes reprovados.
- Regressões de compatibilidade identificadas.
- Ruff check com duas ocorrências.
- Formatação pendente em seis arquivos.

**Atenção:** o estado registrado acima representa uma implementação em desenvolvimento, não uma versão considerada estável.

## 8. Próximo marco

O próximo marco é a consolidação da implementação atual.

Critérios de conclusão:

1. Recuperar a compatibilidade com as interfaces anteriores.
2. Aprovar os 37 testes existentes.
3. Corrigir as ocorrências do Ruff.
4. Validar a nova arquitetura operacional.
5. Executar um ciclo real de atualização no Windows.
6. Registrar os resultados e atualizar a documentação.

Somente depois desse marco deverão ser iniciadas as funcionalidades da próxima fase.

---

**Princípio orientador:** evoluir o geostationaryWallpaper como uma aplicação Windows robusta, leve e autônoma, privilegiando funcionalidades nativas, previsibilidade operacional e preservação do comportamento já validado.