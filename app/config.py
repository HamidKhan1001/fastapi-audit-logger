from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    audit_log_sink: str = "stdout"
    external_log_url: str = ""
    sensitive_keys: str = "password,credit_card,ssn,token,secret,cvv,pin,authorization"
    app_env: str = "development"

    @property
    def sensitive_keys_set(self) -> frozenset[str]:
        return frozenset(k.strip().lower() for k in self.sensitive_keys.split(","))

    model_config = {"env_file": ".env"}


settings = Settings()
