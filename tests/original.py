"""Acesso ao código original dos projetos, no commit base do desafio."""
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
COMMIT_ORIGINAL = "6d1ce62"
PROJETOS = {1: "code-smells-project", 2: "ecommerce-api-legacy", 3: "task-manager-api"}


def linhas_no_original(projeto, arquivo):
    """Número de linhas do arquivo no commit original, ou None se ele não existe lá."""
    r = subprocess.run(
        ["git", "show", f"{COMMIT_ORIGINAL}:{PROJETOS[projeto]}/{arquivo}"],
        cwd=RAIZ, capture_output=True,
    )
    return len(r.stdout.splitlines()) if r.returncode == 0 else None
