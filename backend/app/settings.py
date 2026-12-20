import os
import re

from pydantic import BaseModel, ConfigDict, PositiveInt, field_validator

APP_VERSION = "0.7.1"
ORIGINS = ("http://localhost:5173", "http://127.0.0.1:5173")
HOSTS = ("localhost", "127.0.0.1", "[::1]")


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    file_bytes: PositiveInt = 5 * 1024**2
    resume_chars: PositiveInt = 60000
    job_chars: PositiveInt = 20000
    expanded_bytes: PositiveInt = 20 * 1024**2
    archive_entries: PositiveInt = 512
    compression_ratio: PositiveInt = 200
    pdf_pages: PositiveInt = 60
    pdf_stream_bytes: PositiveInt = 20 * 1024**2
    body_seconds: PositiveInt = 30
    origins: tuple[str, ...] = ORIGINS
    ttl_seconds: PositiveInt = 900
    records: PositiveInt = 20
    store_bytes: PositiveInt = 32 * 1024**2
    concurrency: PositiveInt = 2
    roadmap_weeks: PositiveInt = 12
    roadmap_hours: PositiveInt = 20
    roadmap_goals: PositiveInt = 48
    roadmap_tasks: PositiveInt = 96
    roadmap_resources: PositiveInt = 48
    roadmap_nodes: PositiveInt = 128
    roadmap_note: PositiveInt = 400
    roadmap_bytes: PositiveInt = 512000

    @field_validator("origins", mode="before")
    @classmethod
    def validate_origins(cls, value):
        if isinstance(value, str):
            value = tuple(s.strip() for s in value.split(","))
        for origin in value:
            if not re.fullmatch(r"(?:http://(?:localhost|127\.0\.0\.1)|https://[a-z0-9][a-z0-9.-]*)(?::[0-9]{1,5})?", origin):
                raise ValueError("Use explicit HTTPS or loopback HTTP origins")
            if origin.count(":") > 1 and not 1 <= int(origin.rsplit(":", 1)[1]) <= 65535:
                raise ValueError("Invalid origin port")
        return value

    @classmethod
    def configured(cls):
        return cls(**{k: os.environ["CAREERLENS_" + k.upper()] for k in cls.model_fields
                      if "CAREERLENS_" + k.upper() in os.environ})
