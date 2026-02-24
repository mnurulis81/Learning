from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_FILE = os.getenv("ENV_FILE", ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # -- Application --
    app_name: str = "Bangla Capital"
    app_tagline: str = "Fund + Syndicate"
    app_description: str = ""
    app_url: str = "http://localhost:8000"
    app_env: str = "development"
    debug: bool = True

    # -- Branding --
    brand_primary_color: str = "#7c5cff"
    brand_secondary_color: str = "#2dd4bf"
    brand_logo_url: str = ""
    brand_favicon_url: str = ""
    brand_contact_email: str = "contact@yourdomain.com"
    brand_locations: str = "New York • Dhaka • Global"

    # -- Database --
    database_url: str = "sqlite+aiosqlite:///./bangla_capital.db"

    # -- Auth --
    secret_key: str = "CHANGE-ME"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    password_min_length: int = 8
    require_email_verification: bool = False
    require_admin_approval: bool = True

    # -- CORS --
    cors_origins: str = "http://localhost:3000,http://localhost:8000"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors(cls, v: str | list) -> str:
        if isinstance(v, list):
            return ",".join(v)
        return v

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    # -- Email --
    smtp_enabled: bool = False
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_from_name: str = "Bangla Capital"
    smtp_use_tls: bool = True

    # -- Uploads --
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 25
    allowed_extensions: str = "pdf,doc,docx,xls,xlsx,ppt,pptx,png,jpg,jpeg"

    @property
    def allowed_extensions_list(self) -> List[str]:
        return [e.strip().lower() for e in self.allowed_extensions.split(",") if e.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    # -- Fund --
    fund_target_size: str = ""
    fund_min_commitment: str = ""
    fund_mgmt_fee: str = ""
    fund_carry: str = ""
    fund_vehicle: str = "Delaware LP"
    fund_vintage_year: str = ""

    # -- Syndicate --
    syndicate_annual_fee: str = ""
    syndicate_carry: str = ""
    syndicate_min_investment: str = ""

    # -- Thesis --
    thesis_stages: str = "Pre-Seed to Series A (core focus: Seed)"
    thesis_sectors: str = "Fintech, B2B SaaS, Health, Climate, Logistics, AgTech"
    thesis_geography: str = "Bangladesh + diaspora founders"

    # -- Deal pipeline --
    deal_stages: str = "sourcing,screening,diligence,memo,decision,invested,passed"
    application_statuses: str = "received,under_review,diligence,approved,declined,waitlisted"

    @property
    def deal_stage_list(self) -> List[str]:
        return [s.strip() for s in self.deal_stages.split(",") if s.strip()]

    @property
    def application_status_list(self) -> List[str]:
        return [s.strip() for s in self.application_statuses.split(",") if s.strip()]

    # -- Rate limits --
    rate_limit_per_minute: int = 60
    rate_limit_login_per_minute: int = 10

    # -- Feature flags --
    feature_syndicate_enabled: bool = True
    feature_founder_portal_enabled: bool = True
    feature_document_downloads_enabled: bool = True
    feature_public_portfolio_enabled: bool = True
    feature_contact_form_enabled: bool = True

    # -- Compliance --
    compliance_disclaimer: str = ""

    # -- Analytics --
    google_analytics_id: str = ""

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_sqlite(self) -> bool:
        return "sqlite" in self.database_url


@lru_cache()
def get_settings() -> Settings:
    return Settings()
