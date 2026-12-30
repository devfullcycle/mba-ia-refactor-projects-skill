#!/usr/bin/env python3
"""Instala a skill canônica nos diretórios de Codex, Copilot e Claude."""

from __future__ import annotations

import argparse
import filecmp
import shutil
import sys
from pathlib import Path


PROJECT_LOCATIONS = {
    "codex": Path(".agents/skills/refactor-arch"),
    "copilot": Path(".github/skills/refactor-arch"),
    "claude": Path(".claude/skills/refactor-arch"),
}

USER_LOCATIONS = {
    "codex": Path(".agents/skills/refactor-arch"),
    "copilot": Path(".copilot/skills/refactor-arch"),
    "claude": Path(".claude/skills/refactor-arch"),
}

IGNORED_NAMES = {"__pycache__", ".DS_Store"}
IGNORED_SUFFIXES = {".pyc", ".pyo"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Instala ou verifica a skill refactor-arch em hosts compatíveis."
    )
    parser.add_argument(
        "--agent",
        choices=("codex", "copilot", "claude", "all"),
        required=True,
    )
    parser.add_argument("--scope", choices=("project", "user"), required=True)
    parser.add_argument(
        "--project-root",
        type=Path,
        help="Raiz de destino; obrigatória para --scope project.",
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Diretório fonte da skill (padrão: pai de scripts/).",
    )
    parser.add_argument("--force", action="store_true", help="Atualiza instalação existente.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Compara fonte e destino sem escrever.",
    )
    return parser.parse_args()


def ignored(_: str, names: list[str]) -> set[str]:
    return {
        name
        for name in names
        if name in IGNORED_NAMES or Path(name).suffix in IGNORED_SUFFIXES
    }


def comparable_files(root: Path) -> set[Path]:
    return {
        path.relative_to(root)
        for path in root.rglob("*")
        if path.is_file()
        and not any(part in IGNORED_NAMES for part in path.relative_to(root).parts)
        and path.suffix not in IGNORED_SUFFIXES
    }


def directories_match(source: Path, destination: Path) -> bool:
    if not destination.is_dir():
        return False
    source_files = comparable_files(source)
    destination_files = comparable_files(destination)
    if source_files != destination_files:
        return False
    return all(
        filecmp.cmp(source / relative, destination / relative, shallow=False)
        for relative in source_files
    )


def resolve_destinations(args: argparse.Namespace) -> list[tuple[str, Path]]:
    agents = list(PROJECT_LOCATIONS) if args.agent == "all" else [args.agent]
    if args.scope == "project":
        if args.project_root is None:
            raise ValueError("--project-root é obrigatório para --scope project")
        base = args.project_root.expanduser().resolve()
        locations = PROJECT_LOCATIONS
    else:
        if args.project_root is not None:
            raise ValueError("--project-root não deve ser usado com --scope user")
        base = Path.home()
        locations = USER_LOCATIONS
    return [(agent, base / locations[agent]) for agent in agents]


def install(source: Path, destination: Path, force: bool) -> str:
    if destination.exists():
        if directories_match(source, destination):
            return "ATUALIZADA"
        if not force:
            raise FileExistsError(
                f"destino já existe e difere da fonte: {destination}; use --force"
            )
        shutil.rmtree(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination, ignore=ignored)
    return "INSTALADA"


def main() -> int:
    args = parse_args()
    source = args.source.expanduser().resolve()
    if not (source / "SKILL.md").is_file():
        print(f"ERRO: SKILL.md não encontrado em {source}", file=sys.stderr)
        return 2

    try:
        destinations = resolve_destinations(args)
        for agent, destination in destinations:
            if args.check:
                status = "OK" if directories_match(source, destination) else "DIFERENTE"
            else:
                status = install(source, destination, args.force)
            print(f"{agent}: {status} - {destination}")
    except (FileExistsError, ValueError) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
