"""SPAStaticFiles: client-side routes get index.html, real misses stay 404."""

import asyncio
from pathlib import Path

import pytest
from starlette.exceptions import HTTPException

from app.spa import SPAStaticFiles

INDEX = '<!doctype html><div id="root"></div>'


@pytest.fixture()
def spa(tmp_path: Path) -> SPAStaticFiles:
    (tmp_path / "index.html").write_text(INDEX, encoding="utf-8")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    return SPAStaticFiles(directory=str(tmp_path), html=True)


def _scope(path: str) -> dict:
    return {
        "type": "http",
        "method": "GET",
        "path": path,
        "root_path": "",
        "headers": [],
        "query_string": b"",
    }


def _get(spa: SPAStaticFiles, rel_path: str):
    url_path = "/" if rel_path == "." else "/" + rel_path  # "." is how StaticFiles names "/"
    return asyncio.run(spa.get_response(rel_path, _scope(url_path)))


def _served_file(response) -> str:
    return Path(response.path).name


@pytest.mark.parametrize(
    "path", [".", "demo", "setup", "case/abc-123", "case/abc-123/documents", "some/deep/route"]
)
def test_client_routes_get_index_html(spa, path):
    response = _get(spa, path)
    assert response.status_code == 200
    assert _served_file(response) == "index.html"


def test_real_assets_are_served_as_themselves(spa):
    assert _served_file(_get(spa, "assets/app.js")) == "app.js"


@pytest.mark.parametrize("path", ["assets/missing.js", "favicon.ico", "api/anything", "api"])
def test_missing_files_and_api_paths_stay_404(spa, path):
    with pytest.raises(HTTPException) as exc:
        _get(spa, path)
    assert exc.value.status_code == 404


def test_full_asgi_request_for_a_deep_link_returns_the_app(spa):
    sent: list[dict] = []

    async def receive():
        await asyncio.Event().wait()  # never disconnects

    async def send(message):
        sent.append(message)

    asyncio.run(spa(_scope("/case/abc-123"), receive, send))
    start = next(m for m in sent if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    assert start["status"] == 200
    assert b'<div id="root">' in body
