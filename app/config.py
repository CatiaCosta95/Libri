from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    mongodb_url: str = "mongodb://localhost:27017"
    redis_url: str = "redis://localhost:6379/0"
    cassandra_contact_points: str = "127.0.0.1"
    cassandra_keyspace: str = "social"

    @property
    def cassandra_hosts(self) -> list[str]:
        return [h.strip() for h in self.cassandra_contact_points.split(",")]


settings = Settings()
