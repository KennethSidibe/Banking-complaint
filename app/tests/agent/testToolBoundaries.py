import ast
from pathlib import Path

import pytest

# The tools may only reach the database through ToolService (services/toolService.py).
# Python can't stop an import, so these tests do: they read the files and fail on a forbidden import.

APP_DIR = Path(__file__).parents[2]


def importedModules(relativePath):
    tree = ast.parse((APP_DIR / relativePath).read_text())
    modules = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.append(node.module)
    return modules


@pytest.mark.parametrize("forbidden", ["repositories", "database", "models", "sqlalchemy.orm", "dependencies"])
def testToolsDontReachTheDatabase(forbidden):
    for module in importedModules("agent/tools.py"):
        assert not module.startswith(forbidden), f"agent/tools.py imports {module}"


def testToolsOnlyUseTheToolService():
    services = [module for module in importedModules("agent/tools.py") if module.startswith("services")]

    assert services == ["services.toolService"]


@pytest.mark.parametrize("forbidden", ["repositories", "database", "sqlalchemy"])
def testToolServiceOnlyUsesServices(forbidden):
    for module in importedModules("services/toolService.py"):
        assert not module.startswith(forbidden), f"services/toolService.py imports {module}"
