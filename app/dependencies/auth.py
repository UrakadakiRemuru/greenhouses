from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPBasicCredentials, HTTPBasic

security = HTTPBasic()

credentials_dependency = Annotated[HTTPBasicCredentials, Depends(security)]