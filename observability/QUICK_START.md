# Quick Start - Observabilidade MetaGPT

## Passos Rápidos para Começar

### 1. Instalar AgentOps

```bash
pip install agentops
```

### 2. Configurar API Key

Crie um arquivo `.env` na raiz do projeto:

```bash
AGENTOPS_API_KEY=your-api-key-here
```

Ou exporte como variável de ambiente:

```bash
export AGENTOPS_API_KEY="your-api-key-here"
```

**Onde obter a API key?**
1. Acesse https://app.agentops.ai
2. Crie uma conta ou faça login
3. Vá em Settings → API Keys
4. Copie sua API key

### 3. Executar Exemplo

```bash
python run_metagpt_with_agentops.py
```

### 4. Ver Resultados

1. Acesse https://app.agentops.ai
2. Veja sua sessão na dashboard
3. Explore as métricas:
   - Timeline de execução
   - Chamadas LLM e custos
   - Operações de agentes
   - Execuções de tools
   - Requisições HTTP
   - Comandos shell

## Código Mínimo

```python
from observability import quick_init, end_session

# Inicializar
quick_init(tags=["meu-teste"])

# Usar MetaGPT
from metagpt.software_company import generate_repo
repo = generate_repo("Create a todo app")

# Finalizar
end_session("Success")
```

## O Que É Rastreado?

### ✅ Agentes
- Todas as operações (run, think, act, observe, react)
- Nome e tipo do agente
- Contexto de execução

### ✅ LLM Calls
- Modelo usado
- Tokens (prompt, completion, total)
- Custos
- Latência
- Prompt e resposta

### ✅ Actions
- Todas as execuções de ações
- Agente executando
- Duração

### ✅ Tools
- Chamadas de ferramentas
- Parâmetros
- Resultados

### ✅ I/O
- Requisições HTTP (método, URL, status)
- Comandos shell (comando, código de saída)

## Exemplos de Uso

### Exemplo 1: Uso Básico

```python
from observability import init_observability, end_session

init_observability(tags=["producao", "time-alpha"])

# Seu código MetaGPT aqui
from metagpt.software_company import generate_repo
result = generate_repo("Create a calculator")

end_session("Success")
```

### Exemplo 2: Com Decorator

```python
from observability import observe_session

@observe_session(name="Criar Projeto", tags=["automacao"])
def criar_projeto(prompt):
    from metagpt.software_company import generate_repo
    return generate_repo(prompt)

# Uso
resultado = criar_projeto("Create a game")
```

### Exemplo 3: Tratamento de Erros

```python
from observability import init_observability, end_session

init_observability(tags=["teste"])

try:
    from metagpt.software_company import generate_repo
    result = generate_repo("Create an app")
    end_session("Success")
except Exception as e:
    print(f"Erro: {e}")
    end_session("Fail")
```

## Verificar se Está Funcionando

### 1. Teste de Import

```bash
python3 -c "from observability import init_observability; print('✅ OK')"
```

### 2. Verificar Logs

Durante a execução, você verá:
```
================================================================================
Initializing MetaGPT with AgentOps Observability
================================================================================
Initializing AgentOps...
AgentOps initialized successfully
Applying observability patches to MetaGPT components...
  - Patching Tools...
  - Patching LLM classes...
  - Patching Action classes...
  - Patching Role classes...
All patches applied successfully
MetaGPT observability fully initialized

Observability initialized successfully!
All MetaGPT components are now instrumented for tracking.
```

### 3. Verificar Dashboard

1. Execute seu código
2. Acesse https://app.agentops.ai
3. Você deve ver uma nova sessão com suas tags
4. Clique na sessão para ver detalhes

## Troubleshooting Rápido

### Erro: "AGENTOPS_API_KEY not found"

**Solução**: Configure a variável de ambiente ou passe a key explicitamente:

```python
init_observability(api_key="sua-key-aqui")
```

### Erro: "AgentOps not installed"

**Solução**:

```bash
pip install agentops
```

### Erro: "Failed to apply patches"

**Solução**: Certifique-se de chamar `init_observability()` ANTES de importar MetaGPT:

```python
# ✅ Correto
from observability import init_observability
init_observability()
from metagpt.software_company import generate_repo

# ❌ Errado
from metagpt.software_company import generate_repo
from observability import init_observability
init_observability()
```

### Nenhum dado aparece no dashboard

**Possíveis causas**:
1. API key inválida
2. Firewall bloqueando conexão com AgentOps
3. Sessão não foi finalizada com `end_session()`

**Solução**:
- Verifique a API key
- Teste conexão: `curl https://api.agentops.ai`
- Sempre chame `end_session()` ao final

## Próximos Passos

1. ✅ Execute `run_metagpt_with_agentops.py`
2. ✅ Explore o dashboard AgentOps
3. ✅ Adapte para seu caso de uso
4. ✅ Configure tags personalizadas
5. ✅ Analise custos e performance

## Arquivos Importantes

- `observability/README.md` - Documentação completa
- `observability/IMPLEMENTATION_SUMMARY.md` - Detalhes técnicos
- `run_metagpt_with_agentops.py` - Script principal
- `example_simple_observability.py` - Exemplo simples

## Suporte

Se encontrar problemas:
1. Verifique os logs
2. Consulte `observability/README.md`
3. Verifique `observability/IMPLEMENTATION_SUMMARY.md`
4. Confira a documentação do AgentOps: https://docs.agentops.ai

---

**Pronto!** Sua implementação de observabilidade está completa e funcionando. 🎉
