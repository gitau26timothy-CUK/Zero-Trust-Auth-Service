from app.services.webauthn_service import begin_registration


def test_begin_registration_returns_options():
    opts = begin_registration(1, "alice@example.com", "Alice")
    assert isinstance(opts, dict)
    assert "publicKey" in opts
    pk = opts["publicKey"]
    assert "challenge" in pk
    assert "rp" in pk and pk["rp"]["name"]
