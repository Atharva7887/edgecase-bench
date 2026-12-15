import pytest

from edgecase_bench.models import ModelError, make_model


@pytest.mark.parametrize("spec", ["", "sonnet", "foo:bar", "anthropic:", ":x"])
def test_bad_specs(spec):
    with pytest.raises(ModelError):
        make_model(spec)


def test_api_models_need_keys(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ModelError):
        make_model("anthropic:claude-sonnet-5-5")
    with pytest.raises(ModelError):
        make_model("openai:gpt-x")


def test_api_model_spec(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://example.invalid/v1/")
    m = make_model("openai:some-model")
    assert m.spec == "openai:some-model" and m.base == "https://example.invalid/v1"
