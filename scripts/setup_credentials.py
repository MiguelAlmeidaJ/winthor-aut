
import argparse
from getpass import getpass

from src.core.credentials import CredentialStore


def main():
    parser = argparse.ArgumentParser(
        description="Configuração segura de credenciais"
    )

    parser.add_argument(
        "--scope",
        choices=["cloud", "winthor"],
        required=True,
    )

    args = parser.parse_args()

    print(f"Configurando credenciais: {args.scope}")

    username = input("Usuário: ").strip()
    password = getpass("Senha: ")
    confirmation = getpass("Confirme a senha: ")

    if not username or not password:
        raise ValueError(
            "Usuário e senha são obrigatórios"
        )

    if password != confirmation:
        raise ValueError("As senhas não coincidem")

    store = CredentialStore()

    store.save(
        scope=args.scope,
        username=username,
        password=password,
    )

    print(
        "Credenciais armazenadas com sucesso "
        "no Gerenciador de Credenciais do Windows."
    )


if __name__ == "__main__":
    main()
