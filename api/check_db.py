from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine, text

class S(BaseSettings):
    database_url: str
    database_url_direct: str
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

s = S()
for nome, url in [("pooler", s.database_url), ("direct", s.database_url_direct)]:
    try:
        eng = create_engine(url, connect_args={"prepare_threshold": None})
        with eng.connect() as c:
            print(nome, "OK ->", c.execute(text("select version()")).scalar()[:40])
    except Exception as e:
        print(nome, "ERRO ->", e)