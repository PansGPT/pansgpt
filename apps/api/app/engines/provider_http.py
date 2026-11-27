"""Reusable routing connections; no credentials or request bodies are stored here."""

import asyncio
from weakref import WeakKeyDictionary

import httpx

_clients: WeakKeyDictionary[asyncio.AbstractEventLoop, httpx.AsyncClient] = WeakKeyDictionary()
_title_clients: WeakKeyDictionary[asyncio.AbstractEventLoop, httpx.AsyncClient] = (
    WeakKeyDictionary()
)


def routing_http_client(*, for_title: bool = False) -> httpx.AsyncClient:
    loop = asyncio.get_running_loop()
    clients = _title_clients if for_title else _clients
    client = clients.get(loop)
    if client is None or client.is_closed:
        client = httpx.AsyncClient(
            timeout=None,
            limits=httpx.Limits(
                max_connections=2 if for_title else 32,
                max_keepalive_connections=2 if for_title else 16,
                keepalive_expiry=30,
            ),
        )
        clients[loop] = client
    return client


async def close_provider_http() -> None:
    for clients in (_clients, _title_clients):
        client = clients.pop(asyncio.get_running_loop(), None)
        if client is not None:
            await client.aclose()
