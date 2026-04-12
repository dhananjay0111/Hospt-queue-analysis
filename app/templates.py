import json as _json
from typing import Any

from fastapi.templating import Jinja2Templates


class _SessionAwareTemplates(Jinja2Templates):
    """Jinja2Templates that automatically injects ``session`` into every context."""

    def TemplateResponse(self, *args: Any, **kwargs: Any) -> Any:  # type: ignore[override]
        # Starlette supports two calling conventions:
        #   old: TemplateResponse(name, {"request": req, ...})
        #   new: TemplateResponse(req, name, context)
        if args and isinstance(args[0], str):
            # Old-style: first arg is template name, second is context dict
            ctx: dict[str, Any] = args[1] if len(args) > 1 and isinstance(args[1], dict) else {}
            req = ctx.get("request")
            if req is not None and hasattr(req, "session"):
                ctx.setdefault("session", req.session)
        elif args:
            # New-style: first arg is Request
            req = args[0]
            if len(args) > 2 and isinstance(args[2], dict):
                args[2].setdefault("session", req.session)  # type: ignore[index]
            context = kwargs.get("context")
            if isinstance(context, dict):
                context.setdefault("session", req.session)
        return super().TemplateResponse(*args, **kwargs)


templates = _SessionAwareTemplates(directory="templates")

# ── Custom Jinja2 filters + globals ───────────────────────────────────
templates.env.filters["fromjson"] = lambda s: _json.loads(s or "[]")
templates.env.globals["chr"] = chr
templates.env.globals["get_flashed_messages"] = lambda **kwargs: []
