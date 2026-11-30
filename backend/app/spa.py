"""Static file serving for the React single-page app.

The frontend uses client-side routes (/demo, /setup, /case/<id>, ...). A plain
StaticFiles mount answers those with 404 on a page refresh or a direct link.
SPAStaticFiles falls back to index.html for them so the router can take over.

It never falls back for:
- /api/... paths, so a wrong API URL stays a real 404 and not an HTML page;
- paths that look like files (/assets/missing.js), so broken assets stay 404.
"""

from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope


def _is_client_route(path: str) -> bool:
    """True for paths that should be handled by the React router."""
    parts = path.replace("\\", "/").strip("/").split("/")
    if parts[0] == "api":
        return False
    return "." not in parts[-1]


class SPAStaticFiles(StaticFiles):
    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            return await super().get_response(path, scope)
        except HTTPException as exc:
            if exc.status_code != 404 or not _is_client_route(path):
                raise
            return await super().get_response("index.html", scope)
