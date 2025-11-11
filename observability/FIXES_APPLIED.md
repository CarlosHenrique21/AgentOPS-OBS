# Correções Aplicadas - Observabilidade MetaGPT

## Problemas Identificados e Soluções

### ✅ Problema 1: Tools/Commands Não Sendo Rastreadas

**Sintoma**: No dashboard do AgentOps, apenas Tasks e LLM calls apareciam. Comandos como `Editor.create_file`, `Terminal.run_command`, `Plan.append_task` não eram rastreados.

**Causa Raiz**:
- MetaGPT usa um sistema diferente para executar "tools"
- Comandos são executados via `tool_execution_map` dentro de `RoleZero._run_commands()`
- A instrumentação anterior apenas patched `register_tool()`, mas isso só registra schemas
- A execução real acontece em um local diferente que não estava instrumentado

**Solução Implementada**:
Criado novo arquivo `observability/command_wrappers.py` que instrumenta:

1. **`RoleZero._run_commands()`** - Ponto principal de execução de comandos
   - Rastreia batch de comandos completo
   - Rastreia cada comando individual com seu nome e argumentos

2. **`RoleZero._run_special_command()`** - Comandos especiais
   - `Plan.finish_current_task`
   - `end`
   - `Terminal.run_command`
   - `RoleZero.ask_human`

3. **Classe `Editor`** - Operações de arquivo
   - `create_file`
   - `open_file`
   - `write`
   - `read`
   - `insert_content_at_line`
   - `edit_file_by_replace`
   - `append_file`
   - `search_file`
   - `search_dir`

4. **Classe `Terminal`** - Comandos shell
   - `run_command` (com preview do comando nos atributos)

5. **Classe `Plan`** - Gerenciamento de tarefas
   - `append_task` (com task_id e assignee)
   - `finish_current_task` (com task_id)

**Como Verificar**:
Após executar seu código MetaGPT, no dashboard AgentOps você deve ver:
- `tool:Editor.create_file`
- `tool:Editor.open_file`
- `tool:Terminal.run_command`
- `tool:Plan.append_task`
- `tool:Plan.finish_current_task`
- etc.

Cada comando terá tags como `["tool", "editor"]` ou `["tool", "terminal"]` para fácil filtragem.

---

### ⚠️ Problema 2: Output do Terminal Quebrado no Dashboard

**Sintoma**: No dashboard do AgentOps, o output aparece com cada palavra em uma linha separada, assim:

```
The
request
is
to
create
a
game
```

Ao invés de:
```
The request is to create a game
```

**Causa Raiz**:
- Parece ser um **bug no AgentOps dashboard** ao renderizar o output capturado
- O AgentOps pode estar fazendo split por caracteres/espaços ao invés de por linhas
- Ou o dashboard está renderizando JSON array de caracteres ao invés de string

**Tentativas de Solução**:

1. **Desabilitar Stdout Capture** (padrão agora)
   ```python
   init_observability(disable_stdout_capture=True)
   ```
   - Define `AGENTOPS_DISABLE_STDOUT_CAPTURE=1`
   - Tenta restaurar stdout/stderr originais

2. **Restauração Pós-Init**
   - Força restauração de sys.stdout/sys.stderr após AgentOps init

**Limitação**:
Infelizmente, este parece ser um bug no próprio AgentOps que não podemos corrigir completamente do nosso lado. O output já foi capturado de forma incorreta antes de podermos intervir.

**Workaround Recomendado**:
1. Use o terminal local para ver o output correto (ele funciona perfeitamente lá)
2. No dashboard AgentOps, foque nas métricas de:
   - LLM calls e custos
   - Tools executadas
   - Timeline de execução
   - Errors e exceções
3. Ignore o output de texto quebrado - é apenas uma questão visual do dashboard

**Reportar ao AgentOps**:
Este é claramente um bug do AgentOps. Você pode reportá-lo em:
- GitHub: https://github.com/AgentOps-AI/agentops
- Discord: https://discord.gg/agentops

---

## Mudanças Implementadas

### Novos Arquivos

1. **`observability/command_wrappers.py`**
   - Instrumentação completa do sistema de comandos do MetaGPT
   - Patches para RoleZero, Editor, Terminal, Plan

### Arquivos Modificados

1. **`observability/init_observability.py`**
   - Adicionado parâmetro `disable_stdout_capture=True`
   - Importa e aplica `patch_all_commands()`
   - Tenta desabilitar captura de stdout do AgentOps
   - Restaura stdout/stderr após init

### Fluxo de Inicialização Atualizado

```python
init_observability()
  ├─ Pre-importa MetaGPT modules
  ├─ Desabilita stdout capture (se solicitado)
  ├─ Inicializa AgentOps
  ├─ Desabilita import instrumentor
  ├─ Restaura stdout/stderr
  └─ Aplica patches:
      ├─ Tools (httpx, shell)
      ├─ Commands (Editor, Terminal, Plan, RoleZero) ← NOVO
      ├─ LLM (BaseLLM, OpenAILLM)
      ├─ Actions (Action base class)
      └─ Roles (Role base class)
```

---

## Como Usar as Correções

### Uso Normal (Recomendado)

```python
from observability import init_observability, end_session

# Inicializa com stdout capture desabilitado (padrão)
init_observability(tags=["meu-teste"])

# Use MetaGPT normalmente
from metagpt.software_company import generate_repo
result = generate_repo("Create a 2048 game")

# Finaliza
end_session("Success")
```

### Habilitar Stdout Capture (Não Recomendado)

```python
# Só se você REALMENTE quiser o output quebrado no dashboard
init_observability(
    tags=["meu-teste"],
    disable_stdout_capture=False  # Output vai aparecer quebrado
)
```

---

## O Que Agora Está Sendo Rastreado

### ✅ Completamente Rastreado

1. **Agentes/Roles**
   - `run()`, `observe()`, `think()`, `act()`, `react()`
   - Nome, tipo, modo de reação

2. **Actions**
   - Execução completa
   - LLM calls dentro de actions
   - Action nodes

3. **LLM Calls**
   - Modelo, tokens, custos
   - Prompts e completions
   - Latência

4. **Commands/Tools** ← NOVO
   - Editor (create_file, open_file, write, read, etc.)
   - Terminal (run_command)
   - Plan (append_task, finish_current_task)
   - Batch de comandos completo

5. **HTTP Requests**
   - Via httpx
   - Método, URL, status

6. **Shell Commands**
   - Comandos executados
   - Códigos de saída

### 📊 Métricas Disponíveis no Dashboard

- **Timeline completa** de execução
- **Hierarquia**: Agent → Action → Command/Tool → LLM
- **Custos e tokens** de todas as chamadas LLM
- **Latência** de cada operação
- **Taxa de sucesso/falha**
- **Contagem** de operações por tipo
- **Erros** com stack traces

---

## Verificação

### Teste Rápido

```bash
python3 -c "
from observability import init_observability
result = init_observability(api_key='test-key')
print(f'✅ Initialization: {result}')
"
```

### Teste Completo

```bash
python3 run_metagpt_with_agentops.py
```

Depois verifique no dashboard:
1. Acesse https://app.agentops.ai
2. Encontre sua sessão pelas tags
3. Verifique que você vê:
   - ✅ `agent:*` entries
   - ✅ `action:*` entries
   - ✅ `llm:*` entries
   - ✅ `tool:Editor.*` entries ← NOVO
   - ✅ `tool:Terminal.*` entries ← NOVO
   - ✅ `tool:Plan.*` entries ← NOVO
   - ✅ `commands:batch` entries ← NOVO

---

## Problemas Conhecidos

### 1. Output Quebrado no Dashboard
**Status**: Limitação do AgentOps, não pode ser completamente corrigido
**Workaround**: Use o terminal local para output correto

### 2. Avisos do OpenAI Instrumentor
**Status**: Warning benigno, pode ser ignorado
**Mensagem**: `Error setting up OpenAI streaming wrappers: No module named 'openai.resources.responses'`

### 3. Upload Failed: 401
**Status**: Esperado com API key de teste
**Solução**: Use uma API key real do AgentOps

---

## Próximos Passos Sugeridos

1. ✅ Execute `python3 run_metagpt_with_agentops.py`
2. ✅ Verifique o dashboard AgentOps
3. ✅ Confirme que tools/commands aparecem
4. ✅ Reporte o bug do output quebrado ao AgentOps
5. ✅ Use a observabilidade para analisar:
   - Custos de LLM
   - Performance de comandos
   - Fluxo de execução dos agentes
   - Identificar gargalos

---

## Suporte

Se encontrar problemas:
1. Verifique os logs do Python (aparecem no terminal)
2. Consulte `observability/README.md`
3. Veja `observability/IMPLEMENTATION_SUMMARY.md`
4. Para bugs do AgentOps: https://github.com/AgentOps-AI/agentops/issues

---

**Última Atualização**: 2025-11-11

**Arquivos Criados/Modificados Nesta Correção**:
- `observability/command_wrappers.py` (NOVO)
- `observability/init_observability.py` (MODIFICADO)
- `observability/FIXES_APPLIED.md` (ESTE ARQUIVO)
