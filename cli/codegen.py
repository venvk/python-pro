#!/usr/bin/env python3
# cli/codegen.py — Template-based code generation: boilerplate without AI tokens.

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class GeneratedCode:
    """Result of code generation."""

    name: str
    kind: str  # module, class, function, test, schema, api
    source: str
    path: str = ""

    def to_compact(self) -> str:
        return f"[{self.kind}] {self.name}: {len(self.source.splitlines())} lines"


class TemplateEngine:
    """Generate Python code from templates."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    def module(name: str, docstring: str = "") -> GeneratedCode:
        """Generate a conformant Python module."""
        source = f'''#!/usr/bin/env python3
# {name}.py — {docstring or f"{name} module."}

from __future__ import annotations


def main() -> None:
    """Run {name}."""
    raise NotImplementedError


if __name__ == "__main__":
    main()
'''
        return GeneratedCode(name=name, kind="module", source=source)

    @staticmethod
    def dataclass_model(
        name: str, fields: dict[str, str] | None = None
    ) -> GeneratedCode:
        """Generate a dataclass model with __slots__."""
        fields = fields or {}
        field_lines: list[str] = []
        for fname, ftype in fields.items():
            field_lines.append(f"    {fname}: {ftype}")

        if not field_lines:
            field_lines = ["    pass"]

        fields_str = "\n".join(field_lines)
        source = f'''#!/usr/bin/env python3
# {name.lower()}.py — Data model for {name}.

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class {name}:
    """Data model for {name}."""

{fields_str}
'''
        return GeneratedCode(name=name, kind="dataclass", source=source)

    @staticmethod
    def pydantic_model(
        name: str, fields: dict[str, str] | None = None
    ) -> GeneratedCode:
        """Generate a Pydantic model."""
        fields = fields or {}
        field_lines: list[str] = []
        for fname, ftype in fields.items():
            field_lines.append(f"    {fname}: {ftype}")

        if not field_lines:
            field_lines = ["    pass"]

        fields_str = "\n".join(field_lines)
        source = f'''#!/usr/bin/env python3
# {name.lower()}.py — Pydantic model for {name}.

from __future__ import annotations

from pydantic import BaseModel


class {name}(BaseModel):
    """Pydantic model for {name}."""

{fields_str}
'''
        return GeneratedCode(name=name, kind="pydantic", source=source)

    @staticmethod
    def service(name: str, methods: list[str] | None = None) -> GeneratedCode:
        """Generate a service class."""
        methods = methods or ["process"]
        method_lines: list[str] = []
        for m in methods:
            method_lines.append(
                f'''    async def {m}(self, **kwargs: object) -> dict[str, object]:
        """Execute {m}."""
        raise NotImplementedError
'''
            )

        methods_str = "\n".join(method_lines)
        source = f'''#!/usr/bin/env python3
# {name.lower()}.py — Service layer for {name}.

from __future__ import annotations


class {name}Service:
    """Service layer for {name} operations."""

    __slots__: tuple[str, ...] = ()

{methods_str}'''
        return GeneratedCode(name=f"{name}Service", kind="service", source=source)

    @staticmethod
    def test(name: str, target: str | None = None) -> GeneratedCode:
        """Generate a pytest test file."""
        target = target or name
        source = f'''#!/usr/bin/env python3
# test_{name.lower()}.py — Tests for {target}.

from __future__ import annotations

from pytest import mark


@mark.parametrize(("given", "expected"), [(1, 1)])
def test_{name}(given: int, expected: int) -> None:
    """{name} returns the expected value."""
    assert given == expected
'''
        return GeneratedCode(name=f"test_{name}", kind="test", source=source)

    @staticmethod
    def api_router(name: str, endpoints: list[str] | None = None) -> GeneratedCode:
        """Generate a FastAPI router."""
        endpoints = endpoints or ["list", "create", "get", "update", "delete"]
        route_lines: list[str] = []
        for ep in endpoints:
            match ep:
                case "list":
                    route_lines.append(
                        '@router.get("")\n'
                        f"async def list_{name}s() -> list[dict[str, object]]:\n"
                        f'    """List all {name}s."""\n'
                        "    raise NotImplementedError\n"
                    )
                case "create":
                    route_lines.append(
                        '@router.post("")\n'
                        f"async def create_{name}(data: dict[str, object])"
                        " -> dict[str, object]:\n"
                        f'    """Create a new {name}."""\n'
                        "    raise NotImplementedError\n"
                    )
                case "get":
                    route_lines.append(
                        '@router.get("/{item_id}")\n'
                        f"async def get_{name}(item_id: str) -> dict[str, object]:\n"
                        f'    """Get a {name} by ID."""\n'
                        "    raise NotImplementedError\n"
                    )
                case "update":
                    route_lines.append(
                        '@router.put("/{item_id}")\n'
                        f"async def update_{name}(\n"
                        "    item_id: str, data: dict[str, object]\n"
                        ") -> dict[str, object]:\n"
                        f'    """Update a {name}."""\n'
                        "    raise NotImplementedError\n"
                    )
                case "delete":
                    route_lines.append(
                        '@router.delete("/{item_id}")\n'
                        f"async def delete_{name}(item_id: str) -> None:\n"
                        f'    """Delete a {name}."""\n'
                        "    raise NotImplementedError\n"
                    )

        routes_str = "\n\n".join(route_lines)
        source = f"""#!/usr/bin/env python3
# {name.lower()}_router.py — FastAPI router for {name}.

from __future__ import annotations

from fastapi import APIRouter

router: APIRouter = APIRouter(prefix="/{name.lower()}", tags=["{name}"])


{routes_str}"""
        return GeneratedCode(name=f"{name}_router", kind="router", source=source)

    @staticmethod
    def sqlalchemy_model(
        name: str, fields: dict[str, str] | None = None
    ) -> GeneratedCode:
        """Generate a SQLAlchemy model."""
        fields = fields or {}
        cols_str = "\n".join(
            f"    {fname}: Mapped[{ftype}]" for fname, ftype in fields.items()
        )
        source = f'''#!/usr/bin/env python3
# {name.lower()}.py — SQLAlchemy model for {name}.

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base for ORM models."""


class {name}(Base):
    """SQLAlchemy model for {name}."""

    __tablename__ = "{name.lower()}s"

    id: Mapped[int] = mapped_column(primary_key=True)
{cols_str}
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
'''
        return GeneratedCode(name=name, kind="sqlalchemy", source=source)

    @staticmethod
    def cli_command(name: str, description: str = "") -> GeneratedCode:
        """Generate a command-line program on argparse."""
        source = f'''#!/usr/bin/env python3
# {name}.py — CLI command for {name}.

from __future__ import annotations

from argparse import ArgumentParser, Namespace
from logging import DEBUG, INFO, Logger, basicConfig, getLogger

log: Logger = getLogger(__name__)


def main() -> None:
    """Parse arguments and run {name}."""
    parser: ArgumentParser = ArgumentParser(description="{description or name}")
    parser.add_argument("-v", "--verbose", action="store_true", help="show details")
    args: Namespace = parser.parse_args()
    basicConfig(level=DEBUG if args.verbose else INFO)
    log.debug("Running %s", "{name}")


if __name__ == "__main__":
    main()
'''
        return GeneratedCode(name=name, kind="cli", source=source)


class CodeGenEngine:
    """High-level code generation from specifications."""

    __slots__: tuple[str, ...] = ()

    @staticmethod
    def from_spec(spec: dict[str, object]) -> GeneratedCode:
        """Generate code from a specification dict."""
        kind = str(spec.get("kind", "module"))
        name = str(spec.get("name", "generated"))
        fields = spec.get("fields")
        methods = spec.get("methods")
        endpoints = spec.get("endpoints")
        if fields is not None and (
            not isinstance(fields, dict)
            or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in fields.items()
            )
        ):
            raise ValueError("fields must map names to type strings")
        if methods is not None and (
            not isinstance(methods, list)
            or not all(isinstance(m, str) for m in methods)
        ):
            raise ValueError("methods must be a list of names")
        if endpoints is not None and (
            not isinstance(endpoints, list)
            or not all(isinstance(e, str) for e in endpoints)
        ):
            raise ValueError("endpoints must be a list of names")

        match kind:
            case "module":
                return TemplateEngine.module(name, str(spec.get("docstring", "")))
            case "dataclass":
                return TemplateEngine.dataclass_model(name, fields)
            case "pydantic":
                return TemplateEngine.pydantic_model(name, fields)
            case "service":
                return TemplateEngine.service(name, methods)
            case "test":
                return TemplateEngine.test(name, str(spec.get("target", "")))
            case "router":
                return TemplateEngine.api_router(name, endpoints)
            case "sqlalchemy":
                return TemplateEngine.sqlalchemy_model(name, fields)
            case "cli":
                return TemplateEngine.cli_command(
                    name, str(spec.get("description", ""))
                )
            case _:
                return TemplateEngine.module(name)

    @staticmethod
    def batch(specs: list[dict[str, object]]) -> list[GeneratedCode]:
        """Generate multiple files from specs."""
        return [CodeGenEngine.from_spec(spec) for spec in specs]

    @staticmethod
    def write(generated: GeneratedCode, output_dir: str = ".") -> str:
        """Write generated code to file. Returns file path."""
        path = Path(output_dir) / f"{generated.name.replace('.', '/')}.py"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(generated.source, encoding="utf-8")
        return str(path)
