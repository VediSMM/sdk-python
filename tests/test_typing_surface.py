from __future__ import annotations

import ast
from pathlib import Path

from vedismm.services import SERVICE_OPERATIONS


def test_type_stub_exposes_every_named_service_method() -> None:
    stub = Path("src/vedismm/services.pyi")
    tree = ast.parse(stub.read_text(encoding="utf-8"))
    methods_by_class = {
        node.name: {
            child.name
            for child in node.body
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        for node in tree.body
        if isinstance(node, ast.ClassDef)
    }

    expected = {
        f"_{service.title().replace('_', '')}Service": set(methods)
        for service, methods in SERVICE_OPERATIONS.items()
    }
    expected.update(
        {
            f"_Async{service.title().replace('_', '')}Service": set(methods)
            for service, methods in SERVICE_OPERATIONS.items()
        }
    )

    assert {name: methods_by_class[name] for name in expected} == expected

