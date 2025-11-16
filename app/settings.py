import os
from dotenv import load_dotenv

load_dotenv()

DEBUG = bool(os.getenv("DEBUG")) or False
DB_URL = (f'postgresql+asyncpg://'
          f'{os.getenv('DB_USERNAME', 'user')}:{os.getenv('DB_PASSWORD', 'password')}'
          f'@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME', 'db')}')

ENGINE_ECHO = True if DEBUG else False
