# app/config.py
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    MONGO_URI: str = Field("mongodb://localhost:27017", env="MONGO_URI")
    MASTER_DB_NAME: str = Field("master_db", env="MASTER_DB_NAME")
    MASTER_COLLECTION_NAME: str = Field("organizations", env="MASTER_COLLECTION_NAME")
    JWT_SECRET_KEY: str = Field("supersecret", env="JWT_SECRET_KEY")
    JWT_ALGORITHM: str = Field("HS256", env="JWT_ALGORITHM")
    JWT_EXPIRE_MINUTES: int = Field(60, env="JWT_EXPIRE_MINUTES")

    # pydantic v2 style model config:
    model_config = {
        # load from .env file
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        # ignore environment variables that are not declared in this Settings class
        "extra": "ignore",
    }


settings = Settings()
