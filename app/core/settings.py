import os
from logging.config import dictConfig

from dotenv import load_dotenv

load_dotenv()

DEBUG = bool(os.getenv("DEBUG")) or False
_DB_PATH = (f'{os.getenv('DB_USERNAME', 'user')}:{os.getenv('DB_PASSWORD', 'password')}'
            f'@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME', 'db')}')
DB_URL = f'postgresql+asyncpg://{_DB_PATH}'

ENGINE_ECHO = True if DEBUG else False

# celery
# CELERY_BROKER_URL = f'redis://{os.getenv('REDIS_HOST')}:{os.getenv('REDIS_PORT')}/{os.getenv('REDIS_CELERY_DB')}'
# CELERY_RESULT_BACKEND = f'db+postgresql://{_DB_PATH}'
# CELERY_ACCEPT_CONTENT = ['json']
# CELERY_TASK_SERIALIZER = 'json'
# CELERY_RESULT_SERIALIZER = 'json'
# CELERY_BEAT_SCHEDULER = 'celery.beat:PersistentScheduler'
# CELERY_TIMEZONE = 'UTC'
# CELERY_ENABLE_UTC = True
# CELERY_TASK_TRACK_STARTED = True
# CELERY_RESULT_EXTENDED = True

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
        'root': {
            'handlers': ['console'],
            'level': 'INFO',
        },
        'interpolation': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False
        },
        'communication': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False
        },
    }
}


def setup_logging():
    dictConfig(LOGGING_CONFIG)
