from app.config import Settings


def test_settings_read_unprefixed_keys(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:3001")
    monkeypatch.setenv("SCHEDULER_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "openai_compatible")
    monkeypatch.setenv("LLM_MODEL", "deepseek-chat")
    monkeypatch.setenv("OPENAI_COMPATIBLE_BASE_URL", "https://api.deepseek.com")
    monkeypatch.setenv("OPENAI_COMPATIBLE_API_KEY", "secret")
    monkeypatch.setenv("TAVILY_API_KEY", "tavily-secret")

    settings = Settings()

    assert settings.database_url == "sqlite:///./test.db"
    assert settings.cors_origins == "http://localhost:3000,http://localhost:3001"
    assert settings.scheduler_enabled is True
    assert settings.llm_provider == "openai_compatible"
    assert settings.llm_model == "deepseek-chat"
    assert settings.openai_compatible_base_url == "https://api.deepseek.com"
    assert settings.openai_compatible_api_key == "secret"
    assert settings.tavily_api_key == "tavily-secret"
