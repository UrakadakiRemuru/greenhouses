from aiohttp import ClientTimeout, ClientSession, BasicAuth
from fastapi.security import HTTPBasicCredentials


class Provider:
    '''Базовый контекстный менеджер для взаимодействия с внешними сервисами с BasicAuth.'''

    def __init__(
            self,
            base_url: str,
            credentials: HTTPBasicCredentials,
            timeout: int = 5
    ):
        self.base_url = base_url
        self.auth = BasicAuth(credentials.username, credentials.password)
        self.timeout = ClientTimeout(total=timeout)
        self.session = None

    async def __aenter__(self):
        self.session = ClientSession(self.base_url, auth=self.auth, timeout=self.timeout)
        return self

    async def __aexit__(self, exc_type, exc, tb):
        await self.session.close()


def get_provider(base_url: str, credentials: HTTPBasicCredentials, timeout: int) -> Provider:
    '''Инициализирует провайдера.'''
    return Provider(
        base_url=base_url,
        credentials=credentials,
        timeout=timeout
    )
