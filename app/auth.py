"""Lightweight token guard for operator/admin endpoints.

Opt-in: if the OPERATOR_TOKEN env var is set, protected endpoints require a
matching token via the `X-Operator-Token` header (or `?token=` for convenience
from the browser console pages). If it is unset, the guard is a no-op so local
dev and the test suite work without configuration.

A full login page + per-operator accounts is the recommended next step; this is
the minimum that keeps leads from being world-readable in a deployment.
"""
import os

from fastapi import Header, HTTPException, Query


def require_operator(
    x_operator_token: str | None = Header(default=None),
    token: str | None = Query(default=None),
) -> None:
    expected = os.getenv("OPERATOR_TOKEN")
    if not expected:
        return  # auth disabled in dev
    if (x_operator_token or token) != expected:
        raise HTTPException(status_code=401, detail="invalid or missing operator token")
