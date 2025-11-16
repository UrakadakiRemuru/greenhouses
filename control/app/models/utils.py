from hashlib import sha256


def hash_password(password: str) -> str:
    '''Хэширует пароль в sha256.'''
    return sha256(password.encode('utf-8')).hexdigest()