"""Script para popular o banco com dados iniciais. Apaga os dados existentes."""
from src.app import create_app
from src.config import settings
from src.config.seed import popular
from src.services.auth_service import AuthService

if __name__ == "__main__":
    with create_app().app_context():
        quantidades = popular(AuthService.gerar_hash, settings.SEED_USER_PASSWORD)
    print("Seed concluído com sucesso!")
    for nome, quantidade in quantidades.items():
        print(f"  {quantidade} {nome}")
