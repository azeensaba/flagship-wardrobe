from app.core.config import Settings
def test_production_defaults_to_explicit_auth_configuration()->None:
    s=Settings(environment="production",auth_mode="oidc")
    assert s.auth_mode=="oidc" and s.oidc_audience=="wardrobe-api"
