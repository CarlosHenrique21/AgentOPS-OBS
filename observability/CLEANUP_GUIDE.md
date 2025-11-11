# Guia de Limpeza - Arquivos Deprecados

## Arquivos que Podem Ser Removidos

Os seguintes arquivos da implementação antiga podem ser removidos com segurança, pois foram substituídos pela nova implementação:

### 1. Arquivos Deprecados (podem ser removidos)

```bash
# Context tracking antigo (substituído por trackers.py)
observability/ctx.py

# HTTP wrapping antigo (substituído por tool_wrappers.py)
observability/http_wrap.py

# Subprocess wrapping antigo (substituído por tool_wrappers.py)
observability/subprocess_wrap.py

# Tool registry hooks antigo (substituído por tool_wrappers.py)
observability/hook_tool_registry.py

# Auto wrap antigo (substituído por role_wrappers.py, action_wrappers.py, etc.)
observability/auto_wrap.py

# Manual wrappers (não mais necessário)
observability/manual_wrappers.py
```

### 2. Arquivos Mantidos (IMPORTANTE)

```bash
# ✅ Mantém - Utilities usadas pela nova implementação
observability/agentops_utils.py

# ✅ Mantém - Nova implementação
observability/trackers.py
observability/role_wrappers.py
observability/action_wrappers.py
observability/llm_wrappers.py
observability/tool_wrappers.py
observability/init_observability.py
observability/__init__.py

# ✅ Mantém - Documentação
observability/README.md
observability/QUICK_START.md
observability/IMPLEMENTATION_SUMMARY.md
observability/CLEANUP_GUIDE.md
```

## Comandos para Limpeza

### Opção 1: Backup e Remoção

```bash
# Criar backup
mkdir -p observability_backup
cp observability/ctx.py observability_backup/
cp observability/http_wrap.py observability_backup/
cp observability/subprocess_wrap.py observability_backup/
cp observability/hook_tool_registry.py observability_backup/
cp observability/auto_wrap.py observability_backup/
cp observability/manual_wrappers.py observability_backup/

# Remover arquivos deprecados
rm observability/ctx.py
rm observability/http_wrap.py
rm observability/subprocess_wrap.py
rm observability/hook_tool_registry.py
rm observability/auto_wrap.py
rm observability/manual_wrappers.py
```

### Opção 2: Mover para Pasta "Old"

```bash
# Criar pasta para código antigo
mkdir -p observability/old

# Mover arquivos
mv observability/ctx.py observability/old/
mv observability/http_wrap.py observability/old/
mv observability/subprocess_wrap.py observability/old/
mv observability/hook_tool_registry.py observability/old/
mv observability/auto_wrap.py observability/old/
mv observability/manual_wrappers.py observability/old/
```

### Opção 3: Manter por Enquanto

Se preferir manter os arquivos antigos por precaução, apenas ignore-os. A nova implementação não os usa.

## Estrutura Final Recomendada

Após a limpeza, a pasta `observability/` deve conter:

```
observability/
├── __init__.py                    # API pública
├── __pycache__/                   # Cache Python (ignorar)
├── agentops_utils.py             # Utilities AgentOps
├── trackers.py                   # Context tracking
├── role_wrappers.py              # Instrumentação de Roles
├── action_wrappers.py            # Instrumentação de Actions
├── llm_wrappers.py               # Instrumentação de LLM
├── tool_wrappers.py              # Instrumentação de Tools
├── init_observability.py         # Inicialização principal
├── README.md                      # Documentação completa
├── QUICK_START.md                # Quick start guide
├── IMPLEMENTATION_SUMMARY.md     # Resumo técnico
└── CLEANUP_GUIDE.md              # Este arquivo
```

## Verificação Pós-Limpeza

Após remover os arquivos, teste a implementação:

```bash
# Teste 1: Imports
python3 -c "from observability import init_observability; print('✅ Imports OK')"

# Teste 2: Execução
python run_metagpt_with_agentops.py

# Teste 3: Exemplo simples
python example_simple_observability.py
```

## Cache Python

Você também pode limpar o cache Python se desejar:

```bash
# Remover cache
rm -rf observability/__pycache__

# O Python irá recriá-lo automaticamente quando necessário
```

## Quando Fazer a Limpeza?

**Recomendação**: Faça a limpeza APÓS testar a nova implementação e confirmar que está funcionando corretamente.

**Timeline sugerida**:
1. ✅ Teste a nova implementação (1-2 dias)
2. ✅ Verifique no AgentOps dashboard
3. ✅ Confirme que todos os dados estão sendo rastreados
4. ✅ Faça backup do código antigo
5. ✅ Remova arquivos deprecados

## Rollback (se necessário)

Se precisar reverter para o código antigo:

```bash
# Se fez backup
cp observability_backup/* observability/

# Se moveu para "old"
cp observability/old/* observability/
```

## Notas Importantes

1. **Não remova `agentops_utils.py`** - Este arquivo é usado pela nova implementação
2. **Não remova `__init__.py`** - Novo arquivo com exports atualizados
3. **O cache Python é seguro remover** - Será recriado automaticamente
4. **Faça backup antes de remover** - Sempre seguro ter um plano B

## Confirmação de Limpeza Bem-Sucedida

Após limpar, você deve ter:
- ✅ 8 arquivos Python principais
- ✅ 4 arquivos de documentação
- ✅ 1 pasta `__pycache__` (ou `old/` se optou por mover)
- ✅ Imports funcionando
- ✅ Testes passando
- ✅ Dashboard AgentOps mostrando dados

---

**Importante**: A limpeza é OPCIONAL. A nova implementação funciona independentemente dos arquivos antigos existirem ou não.
