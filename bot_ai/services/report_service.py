"""
Загрузка PDF/Excel из приложения для отправки в Telegram
"""
from __future__ import annotations

import re
from urllib.parse import unquote

import httpx

from config import REPORT_AUTH_COOKIE, REPORT_AUTH_HEADER_NAME, REPORT_AUTH_HEADER_VALUE, REPORT_BASE_URL


def _build_headers() -> dict:
    headers = {}
    if REPORT_AUTH_COOKIE:
        headers["Cookie"] = REPORT_AUTH_COOKIE
    if REPORT_AUTH_HEADER_NAME and REPORT_AUTH_HEADER_VALUE:
        headers[REPORT_AUTH_HEADER_NAME] = REPORT_AUTH_HEADER_VALUE
    return headers


def _extract_filename(response: httpx.Response, fallback: str) -> str:
    cd = response.headers.get("content-disposition", "")
    match_utf = re.search(r"filename\*=UTF-8''([^;]+)", cd, re.I)
    if match_utf:
        return unquote(match_utf.group(1))
    match_plain = re.search(r'filename="?([^";]+)"?', cd, re.I)
    if match_plain:
        return match_plain.group(1)
    return fallback


async def fetch_report_file(report_type: str, client_id: str) -> tuple[bytes, str, str]:
    if not REPORT_BASE_URL:
        raise RuntimeError("REPORT_BASE_URL не настроен")

    suffix = "pdf" if report_type == "pdf" else "excel"
    url = f"{REPORT_BASE_URL.rstrip('/')}/{suffix}/{client_id}"
    fallback_name = f"report_{client_id}.{ 'pdf' if report_type == 'pdf' else 'xlsx' }"
    content_type = "application/pdf" if report_type == "pdf" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
        response = await client.get(url, headers=_build_headers())
    response.raise_for_status()

    filename = _extract_filename(response, fallback_name)
    return response.content, filename, response.headers.get("content-type", content_type)
