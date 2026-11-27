
from dataclasses import dataclass, field

from keyring.backends.Windows import WinVaultKeyring


@dataclass(frozen=True)
class Credentials:
    username: str
    password: str = field(repr=False)


class CredentialStore:

    SERVICE = "winthor-worker"

    def __init__(self):
        self.backend = WinVaultKeyring()

    def save(self, scope, username, password):
        self.backend.set_password(
            self.SERVICE,
            f"{scope}:password",
            password,
        )

        self.backend.set_password(
            self.SERVICE,
            f"{scope}:username",
            username,
        )

    def get(self, scope) -> Credentials:
        username = self.backend.get_password(
            self.SERVICE,
            f"{scope}:username",
        )

        password = self.backend.get_password(
            self.SERVICE,
            f"{scope}:password",
        )

        if not username or not password:
            raise RuntimeError(
                f"Credenciais não configuradas: {scope}"
            )

        return Credentials(
            username=username,
            password=password,
        )
