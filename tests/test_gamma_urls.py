from manual_to_slides.integrations.gamma_urls import (
    is_api_gamma_id,
    parse_gamma_doc_url,
    resolve_template_id,
)


def test_parse_gamma_doc_url():
    parsed = parse_gamma_doc_url(
        "https://gamma.app/docs/Hello-I-Am-Here-pyujba9do04c82c?mode=doc"
    )
    assert parsed.slug == "Hello-I-Am-Here-pyujba9do04c82c"
    assert parsed.title_part == "Hello-I-Am-Here"


def test_is_api_gamma_id():
    assert is_api_gamma_id("g_abc123")
    assert not is_api_gamma_id("pyujba9do04c82c")
