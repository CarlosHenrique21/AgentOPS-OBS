# observability/auto_wrap.py
from __future__ import annotations
import importlib
import inspect
import pkgutil
from types import ModuleType
from typing import Any, Callable, Optional
# NÃO importar metagpt no nível do módulo - causa problemas de import circulares
from .agentops_utils import operation, build_tool_name

# ---- Configurações ----
TOOLS_PACKAGE = "metagpt.tools"
ACTIONS_PACKAGE = "metagpt.actions"
ROLES_PACKAGE = "metagpt.roles"

# Funções que NÃO queremos embrulhar (helpers internos etc.)
DEFAULT_TOOL_EXCLUDES = {
    "__all__", "__version__", "__doc__", "__path__", "__spec__", "__package__", "__file__", "__name__",
}

# Se alguma tool "quebrar" com *args/**kwargs, você pode por aqui para pular
PER_FUNC_EXCLUDES: set[tuple[str, str]] = set()
# exemplo: PER_FUNC_EXCLUDES.add(("metagpt.tools.some_mod", "very_dynamic_function"))

# Módulos que NÃO queremos embrulhar (ruído interno)
DEFAULT_TOOL_MODULE_EXCLUDES = {
    "metagpt.tools.tool_registry",
    "metagpt.tools.tool_convert",
    "metagpt.tools.tool_recommend",  # mantém só se você quiser medir o BM25
}

# Funções internas que NÃO queremos embrulhar
DEFAULT_TOOL_FUNC_EXCLUDES = {
    "register_tool",
    "make_schema",
    "convert_code_to_tool_schema",
    "get_class_method_docstring",
    "function_docstring_to_schema",
    "remove_spaces",
    "validate_tool_names",
}

# --- REMOVIDO: código quebrado que referenciava 'modules' não definido ---
# Este código estava rodando no import e causando problemas

# --- AJUSTE o filtro de membros/funções ---
def _is_public_callable(name: str, obj: object) -> bool:
    if name.startswith("_"):
        return False
    if name in DEFAULT_TOOL_EXCLUDES:
        return False
    if name in DEFAULT_TOOL_FUNC_EXCLUDES:
        return False
    if inspect.isclass(obj):
        return False
    return inspect.isfunction(obj) or inspect.iscoroutinefunction(obj)

# --- IMPORTANTE: decorar a função ORIGINAL diretamente (preserva assinatura) ---
def _wrap_function(module: ModuleType, fn_name: str):
    original = getattr(module, fn_name)
    tool_span_name = build_tool_name(module.__name__, fn_name)
    wrapped = operation(
        name=tool_span_name,
        tags=["tool"],
        # o nosso decorator já remove 'attributes' se a sua versão não suportar
        attributes={"tool_module": module.__name__, "tool_name": fn_name}
    )(original)
    setattr(module, fn_name, wrapped)


def wrap_all_tools(package_name: str = TOOLS_PACKAGE, per_func_excludes: Optional[set[tuple[str, str]]] = None):
    """
    Varre todos os submódulos de metagpt.tools.* e embrulha funções públicas.
    """
    per_func_excludes = per_func_excludes or PER_FUNC_EXCLUDES
    pkg = importlib.import_module(package_name)

    # inclui o módulo raiz
    modules = [pkg]

    # Descobre submódulos (metagpt.tools.*)
    if hasattr(pkg, "__path__"):
        for info in pkgutil.walk_packages(pkg.__path__, pkg.__name__ + "."):
            try:
                modules.append(importlib.import_module(info.name))
            except Exception:
                # Não falha a instrumentação inteira por causa de 1 módulo
                continue

    # Envolve funções públicas de cada módulo
    for mod in modules:
        for name, obj in inspect.getmembers(mod):
            if not _is_public_callable(name, obj):
                continue
            key = (mod.__name__, name)
            if key in per_func_excludes:
                continue
            try:
                _wrap_function(mod, name)
            except Exception:
                # Evita derrubar tudo: se alguma função for “esquisita”, apenas pula
                continue

def wrap_all_actions(package_name: str = ACTIONS_PACKAGE):
    base_mod = importlib.import_module("metagpt.actions.action")
    ActionBase = getattr(base_mod, "Action", None)
    if ActionBase is None:
        return

    pkg = importlib.import_module(package_name)
    if hasattr(pkg, "__path__"):
        for info in pkgutil.walk_packages(pkg.__path__, pkg.__name__ + "."):
            try:
                importlib.import_module(info.name)
            except Exception:
                continue

    for cls in ActionBase.__subclasses__():
        run = getattr(cls, "run", None)
        if run is None or not callable(run):
            continue
        if getattr(run, "__wrapped__", None):
            continue

        span_name = f"action:{cls.__module__.replace('metagpt.', '')}.{cls.__name__}.run"
        wrapped = operation(name=span_name, tags=["action"])(run)
        setattr(cls, "run", wrapped)


# observability/auto_wrap.py
def wrap_all_roles(package_name: str = ROLES_PACKAGE):
    try:
        base_mod = importlib.import_module("metagpt.roles.role")
    except Exception:
        # Falhou ao importar roles (ciclo/side-effects) -> não wrapa roles
        return
    RoleBase = getattr(base_mod, "Role", None)
    if RoleBase is None:
        return
    # (Se quiser tentar listar subclasses aqui, faça igual às actions.
    # Mas por ora, deixe sem chamada até estabilizarmos.)

