# Direção do projeto • Ciclo 1

Revisão de 24/12/2026. Base local chore/baseline-hardening em 0aba3c0. A versão 0.1.0.dev0 identifica o pacote em desenvolvimento.

## Contratos e escolhas

O lançador cria a aplicação no pacote src/geostationary_wallpaper. domain define os contratos Source, Storage e Desktop e os modelos Record e State. application coordena a atualização. noaa, storage e windows implementam as interfaces. scheduler usa tempo monotônico. cli configura as dependências e terminal apresenta os eventos. A TUI usa uma thread de trabalho e uma thread de interação. A CLI linear compartilha o mesmo núcleo.

O produto fixo é GOES-19 ABI Full Disk GeoColor JPEG de 5424 × 5424. A referência UTC é truncada para dez minutos. São consultados até 19 horários em três horas, sempre acima do último horário observado. O primeiro candidato válido encerra a procura. Um 404 ou JPEG inválido permite recuar. Um erro transitório interrompe a busca. O nome do arquivo informa o horário nominal do produto, não a hora de publicação.

O download usa blocos de 64 KiB, limite de 100 MiB para o conteúdo recebido, timeouts de conexão e leitura de 10 e 60 segundos e controle de 180 segundos entre verificações durante a transferência. A decodificação integral usa memória adicional. O hash SHA-256 identifica bytes idênticos. Uma duplicata com arquivo ativo íntegro avança apenas o horário observado.

A política de repetição usa 10, 20, 40, 80, 160 e 300 segundos, com acréscimo aleatório de até 10% limitado a 300 s. Retry-After pode prolongar a espera. HTTP 408, 429, erros 5xx, falhas de transporte e de E/S acionam repetição. HTTP inesperado, inclusive 304 sem requisição condicional, aguarda o próximo ciclo normal. Ao ultrapassar o período, o programa espera outro intervalo completo.

## Consistência

A ordem é validar em memória, publicar JPEG temporário, registrar intenção em JSON, aplicar via SystemParametersInfoW, confirmar o estado e limpar. O retorno da API indica aceitação pelo Windows. Não há inspeção visual automática. Uma falha de gravação após a chamada deixa a intenção disponível para recuperação. O processo consulta o caminho atual ao retomar e pode repetir a aplicação quando não consegue confirmar o resultado anterior. Uma pendência íntegra tem prioridade por até três horas. Se expirar ou perder o JPEG, conserva-se o limite de tempo e busca-se uma imagem posterior.

Só JPEGs mais antigos com nome gerenciado e prefixo de hash correspondente são elegíveis para limpeza. Falhas e interrupções podem deixar resíduos. O bloqueio exclusivo protege as instâncias desta versão. O arquivo de bloqueio pode permanecer no disco. Estado ilegível suspende a atualização para impedir regressão. Faça uma cópia do JSON antes de qualquer reparo. Se ambos os registros forem perdidos, o aplicativo não conhece o último horário aplicado.

## Continuidade

A referência histórica está em archive/legacy. As interfaces de download em lote e listagem da pasta foram retiradas. O objetivo de teste é validar os novos contratos. O próximo passo é verificar, com consentimento do usuário, uma consulta real e a persistência do wallpaper no Windows após reinício. O suporte a outros sistemas, múltiplos monitores e inicialização automática permanece fora deste ciclo.
