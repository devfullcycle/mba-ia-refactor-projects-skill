
import argparse
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

LANGUAGES = {
    ".cs": "C#",
    ".java": "Java",
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".php": "PHP",
    ".go": "Go",
    ".rs": "Rust",
    ".rb": "Ruby",
    ".vue": "Vue",
}

IGNORED_DIRECTORIES = {
    ".git",
    "node_modules",
    "dist",
    "build",
    "bin",
    "obj",
    "vendor",
    "__pycache__",
    ".venv",
    "coverage",
}

FRAMEWORK_MARKERS = {
    "angular.json": "Angular",
    "next.config.js": "Next.js",
    "next.config.ts": "Next.js",
    "next.config.mjs": "Next.js",
    "manage.py": "Possível Django",
    "artisan": "Possível Laravel",
}

DEPENDENCY_FRAMEWORKS = {
    "flask": "Flask",
    "django": "Django",
    "fastapi": "FastAPI",
    "express": "Express",
    "@nestjs/core": "NestJS",
    "next": "Next.js",
    "rails": "Ruby on Rails",
    "laravel/framework": "Laravel",
    "spring-boot": "Spring Boot",
}

DATABASE_DEPENDENCIES = {
    "sqlite3": "SQLite",
    "better-sqlite3": "SQLite",
    "flask-sqlalchemy": "SQLAlchemy",
    "sqlalchemy": "SQLAlchemy",
    "psycopg": "PostgreSQL",
    "psycopg2": "PostgreSQL",
    "pg": "PostgreSQL",
    "mysql": "MySQL",
    "pymysql": "MySQL",
    "mongoose": "MongoDB",
    "mongodb": "MongoDB",
    "redis": "Redis",
}

DATABASE_CODE_MARKERS = {
    "sqlite3": "SQLite",
    "sqlalchemy": "SQLAlchemy",
    "psycopg": "PostgreSQL",
    "mongoose": "MongoDB",
}

ENTRY_POINT_NAMES = {
    "app.py", "main.py", "manage.py", "wsgi.py", "asgi.py",
    "app.js", "server.js", "index.js", "main.js",
    "app.ts", "server.ts", "index.ts", "main.ts",
}

DISCOVERY_CONTENT_HINTS = {
    "app", "main", "server", "route", "controller", "model",
    "manager", "database", "repository", "api",
}

DOMAIN_STOPWORDS = {
    "admin", "api", "app", "application", "base", "common",
    "config", "configuration", "controller", "controllers", "core",
    "database", "db", "default", "handler", "handlers", "health",
    "helper", "helpers", "http", "index", "main", "manager",
    "init", "lock", "package", "requirements",
    "middleware", "middlewares", "model", "models", "public",
    "repository", "repositories", "route", "routes", "server",
    "service", "services", "src", "static", "status", "test", "tests",
    "util", "utils", "view", "views", "v1", "v2",
}

ROUTE_LITERAL_PATTERN = re.compile(r"[\"'`](/[^\"'`\s]*)[\"'`]")
TABLE_PATTERNS = (
    re.compile(
        r"\b(?:delete\s+from|insert\s+into|update|create\s+table|join)\s+"
        r"[\"'`\[]?([A-Za-z_][A-Za-z0-9_]*)",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bselect\b[\s\S]{0,300}?\bfrom\s+"
        r"[\"'`\[]?([A-Za-z_][A-Za-z0-9_]*)",
        re.IGNORECASE,
    ),
)
DECLARED_TYPE_PATTERN = re.compile(
    r"\b(?:class|interface|record|struct)\s+([A-Za-z_][A-Za-z0-9_]*)"
)

MANIFESTS = {
    "package.json",
    "pom.xml",
    "build.gradle",
    "requirements.txt",
    "pyproject.toml",
    "composer.json",
    "go.mod",
    "Cargo.toml",
    "Dockerfile",
}

SYMBOL_PATTERN = re.compile(
    r"\b(class|interface|enum|struct|def|function|record)"
    r"\s+([A-Za-z_]\w*)"
)


def identifier_words(value):
    return [
        match.group(0).lower()
        for match in re.finditer(
            r"[A-Z]+(?=[A-Z][a-z]|\b)|[A-Z]?[a-zÀ-ÿ]+|[0-9]+",
            value.replace("_", " ").replace("-", " ")
        )
    ]


def add_domain_signal(signals, value, source, weight):
    for token in identifier_words(value):
        if (
            len(token) < 3
            or token.isdigit()
            or token in DOMAIN_STOPWORDS
        ):
            continue
        signal = signals.setdefault(
            token, {"score": 0, "sources": set()}
        )
        signal["score"] += weight
        signal["sources"].add(source)


def project_files(root):
    result = subprocess.run(
        [
            "git", "-C", str(root),
            "ls-files", "-z",
            "--cached", "--others",
            "--exclude-standard"
        ],
        capture_output=True
    )

    if result.returncode == 0:
        candidates = (
            root / name
            for name in set(
                result.stdout.decode(
                    "utf-8", errors="replace"
                ).split("\0")
            )
            if name
        )
    else:
        candidates = root.rglob("*")

    for path in candidates:
        if not path.is_file() or path.is_symlink():
            continue

        relative = path.relative_to(root)

        if any(
            part in IGNORED_DIRECTORIES
            for part in relative.parts
        ):
            continue

        if not path.resolve().is_relative_to(root):
            continue

        yield path


def discover(root):
    languages = Counter()
    directories = Counter()
    frameworks = set()
    manifests = []
    source_files = []
    entry_points = []
    databases = set()
    domain_signals = {}
    file_count = 0

    for path in project_files(root):
        relative = path.relative_to(root)
        file_count += 1

        language = LANGUAGES.get(path.suffix)

        if language:
            languages[language] += 1
            source_files.append(str(relative))

        if path.name.lower() in ENTRY_POINT_NAMES:
            entry_points.append(str(relative))

        for part in relative.parts:
            stem = Path(part).stem
            add_domain_signal(domain_signals, stem, "path", 1)

        stem_parts = re.findall(
            r"[A-Z]?[a-z]+|[A-Z]+(?=[A-Z]|$)", path.stem
        )
        stem_tokens = {part.lower() for part in stem_parts}
        stem_tokens.update(
            token[:-1] for token in list(stem_tokens)
            if token.endswith("s")
        )
        path_tokens = {
            token
            for part in relative.parts
            for token in identifier_words(Path(part).stem)
        }
        structural_tokens = stem_tokens | path_tokens
        structural_tokens.update(
            token[:-1] for token in list(structural_tokens)
            if token.endswith("s")
        )
        inspect_for_hints = (
            path.name.lower() in ENTRY_POINT_NAMES
            or bool(structural_tokens & DISCOVERY_CONTENT_HINTS)
            or path.suffix.lower() == ".http"
        )
        if inspect_for_hints and path.stat().st_size <= 128_000:
            content_hint = path.read_text(
                encoding="utf-8", errors="replace"
            )
            for route in ROUTE_LITERAL_PATTERN.findall(content_hint):
                for segment in route.split("/"):
                    if segment and not segment.startswith((":", "<", "{")):
                        add_domain_signal(
                            domain_signals, segment, "route", 3
                        )
            for table_pattern in TABLE_PATTERNS:
                for table in table_pattern.findall(content_hint):
                    add_domain_signal(
                        domain_signals, table, "table", 3
                    )
            for declared_type in DECLARED_TYPE_PATTERN.findall(content_hint):
                add_domain_signal(
                    domain_signals,
                    declared_type,
                    "declared_type",
                    2,
                )
            for marker, database in DATABASE_CODE_MARKERS.items():
                if marker in content_hint.lower():
                    databases.add(database)

        if len(relative.parts) > 1:
            directories[relative.parts[0]] += 1

        if path.name in FRAMEWORK_MARKERS:
            frameworks.add(FRAMEWORK_MARKERS[path.name])

        if (
            path.name in MANIFESTS
            or path.suffix in {".csproj", ".sln"}
        ):
            manifests.append(str(relative))

            if path.stat().st_size <= 1_000_000:
                content = path.read_text(
                    encoding="utf-8", errors="replace"
                ).lower()
                for dependency, framework in DEPENDENCY_FRAMEWORKS.items():
                    if dependency in content:
                        frameworks.add(framework)
                for dependency, database in DATABASE_DEPENDENCIES.items():
                    if dependency in content:
                        databases.add(database)

    domain_candidates = [
        {
            "term": term,
            "score": evidence["score"],
            "sources": sorted(evidence["sources"]),
        }
        for term, evidence in sorted(
            domain_signals.items(),
            key=lambda item: (-item[1]["score"], item[0]),
        )
        if evidence["score"] >= 2
    ][:20]

    return {
        "level": 0,
        "total_files": file_count,
        "source_file_count": len(source_files),
        "languages": dict(languages.most_common()),
        "framework_indicators": sorted(frameworks),
        "database_indicators": sorted(databases),
        "directories": dict(directories.most_common()),
        "manifests": sorted(manifests),
        "entry_point_candidates": sorted(entry_points),
        "domain_candidates": domain_candidates,
        "next_step": "Inspect manifests and map architecture"
    }


def read_lines(path):
    if path.suffix not in LANGUAGES:
        raise ValueError("Unsupported source file")

    if path.stat().st_size > 2_000_000:
        raise ValueError("Source file exceeds size limit")

    return path.read_text(
        encoding="utf-8", errors="replace"
    ).splitlines()


def symbols(root, path):
    lines = read_lines(path)
    results = []

    for number, line in enumerate(lines, start=1):
        for match in SYMBOL_PATTERN.finditer(line):
            results.append({
                "type": match.group(1),
                "name": match.group(2),
                "line": number
            })

    return {
        "level": 2,
        "file": str(path.relative_to(root)),
        "analysis": "heuristic",
        "symbols": results
    }


def inspect(root, path, start, end):
    if start < 1 or end < start:
        raise ValueError("Invalid line range")

    if end - start + 1 > 150:
        raise ValueError("Maximum of 150 lines per request")

    lines = read_lines(path)

    return {
        "level": 3,
        "file": str(path.relative_to(root)),
        "start": start,
        "end": min(end, len(lines)),
        "content": [
            {"line": index + 1, "code": lines[index]}
            for index in range(start - 1, min(end, len(lines)))
        ]
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=["discover", "symbols", "inspect"]
    )
    parser.add_argument("--root", default=".")
    parser.add_argument("--file")
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--end", type=int, default=100)

    args = parser.parse_args()
    root = Path(args.root).resolve()

    if args.command == "discover":
        result = discover(root)
    else:
        if not args.file:
            parser.error("--file is required")

        path = (root / args.file).resolve()

        if not path.is_relative_to(root):
            parser.error("File is outside the project")

        if args.command == "symbols":
            result = symbols(root, path)
        else:
            result = inspect(
                root, path, args.start, args.end
            )

    print(json.dumps(
        result, indent=2, ensure_ascii=False
    ))


if __name__ == "__main__":
    main()
