# Validação com a comunidade

## Rodada 1 — 05/12/2026

- Participante: Ana Paula Souza, coordenação da associação (representante do público externo).
- Formato: teste presencial, celular Android, protótipo funcional.
- Tarefas: iniciar o registro de entrega, registrar uma entrega para Maria Silva (1 arroz e 2 leites) e interpretar os alertas.
- Resultado: 3 de 3 tarefas concluídas. Tempo da tarefa central: 95 s. Satisfação: 5/5.
- Observações: a participante compreendeu os cartões do menu e os alertas com texto + ícone. Hesitou no seletor de família, que estava ordenado por nome e não por prioridade.

## Rodada 2 — 06/12/2026

- Participante: Carlos Lima, voluntário de estoque (representante dos usuários diretos secundários).
- Formato: teste presencial, mesmo dispositivo e roteiro.
- Resultado: 3 de 3 tarefas concluídas. Tempo da tarefa central: 110 s. Satisfação: 4/5.
- Observações: o voluntário tentou confirmar a entrega sem selecionar item e recebeu a mensagem "Selecione a família e pelo menos um item"; considerou a mensagem clara. Sugeriu destacar a prioridade da família na lista.

## Melhorias implementadas após as rodadas

1. Foco visível reforçado em botões, campos e seletores para navegação por teclado.
2. Mensagens de confirmação e erro com `aria-live` para leitores de tela.
3. Ordenação da lista de famílias mantida por nome, com prioridade exibida ao lado (evita mudança inesperada na rodada).
4. Teste automatizado para família inexistente no atendimento.

## Critérios de aceitação

- 100% das tarefas sem ajuda direta: atingido (3/3 nas duas rodadas).
- Tarefa central em até 120 s: atingido (95 s e 110 s).
- Satisfação mínima 4/5: atingido (5/5 e 4/5).

As evidências visuais estão em `docs/evidencias/`.
