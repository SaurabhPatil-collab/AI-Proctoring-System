import os
import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials


security = HTTPBasic()
DEFAULT_USERNAME = "admin"
DEFAULT_PASSWORD = "change-me"


def get_auth_settings():
    username = os.getenv("PROCTOR_ADMIN_USERNAME", DEFAULT_USERNAME)
    password = os.getenv("PROCTOR_ADMIN_PASSWORD", DEFAULT_PASSWORD)
    return {
        "username": username,
        "password": password,
        "using_default_password": password == DEFAULT_PASSWORD,
    }


def require_auth(credentials: HTTPBasicCredentials = Depends(security)):
    settings = get_auth_settings()
    valid_username = secrets.compare_digest(credentials.username, settings["username"])
    valid_password = secrets.compare_digest(credentials.password, settings["password"])

    if not (valid_username and valid_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials.",
            headers={"WWW-Authenticate": "Basic"},
        )

    return {"username": settings["username"]}
