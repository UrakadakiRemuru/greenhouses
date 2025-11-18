import os
from logging.config import dictConfig

from dotenv import load_dotenv

load_dotenv()

DEBUG = bool(os.getenv("DEBUG")) or False
DB_URL = (f'postgresql+asyncpg://'
          f'{os.getenv('DB_USERNAME', 'user')}:{os.getenv('DB_PASSWORD', 'password')}'
          f'@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME', 'db')}')

ENGINE_ECHO = True if DEBUG else False

LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'default': {
            'format': '[%(asctime)s] [%(name)s] [%(levelname)s] [%(message)s)]',
            'datefmt': '%d.%m.%Y %H:%M:%S',
        }
    },
    'handlers': {
        'console': {
            'formatter': 'default',
            'class': 'logging.StreamHandler',
        }
    },
    'loggers': {
        'interpolation': {
            'handlers': ['console'],
            'level': 'INFO',
        },
        'communication': {
            'handlers': ['console'],
            'level': 'INFO',
        },
    }
}


def setup_logging():
    dictConfig(LOGGING_CONFIG)
