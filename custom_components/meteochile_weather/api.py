"""Small client for the MeteoChile Climatología station API."""
from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

API_URL = "https://climatologia.meteochile.gob.cl/application/servicios/getEmaResumenDiario/{station_id}"
REQUEST_TIMEOUT = 10


class MeteoChileApiError(Exception):
    """The API could not be reached or returned an unexpected answer."""


class MeteoChileAuthError(MeteoChileApiError):
    """The API rejected the email or token."""


class MeteoChileStationError(MeteoChileApiError):
    """The API answered, but without data for the station."""


async def async_fetch_station(
    session: aiohttp.ClientSession, station_id: str, email: str, token: str
) -> dict[str, Any]:
    """Fetch the daily summary of a station.

    Credentials go in ``params`` and error messages never include the URL,
    so the token and email do not end up in the Home Assistant log.
    """
    url = API_URL.format(station_id=station_id)
    params = {"usuario": email, "token": token}
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            async with session.get(url, params=params) as response:
                if response.status >= 400:
                    raise MeteoChileApiError(f"HTTP {response.status}")
                data = await response.json(content_type=None)
    except MeteoChileApiError:
        raise
    except TimeoutError as err:
        raise MeteoChileApiError("Timeout") from err
    except aiohttp.ClientError as err:
        raise MeteoChileApiError(type(err).__name__) from err
    except ValueError as err:
        raise MeteoChileApiError("Invalid JSON response") from err

    if not isinstance(data, dict):
        raise MeteoChileApiError("Unexpected response")

    station = data.get("datosEstacion")
    if not station:
        # Bad credentials: {"mensaje": "Token no corresponde ..."}
        # Unknown station: {"error": "Información no disponible"}
        message = str(data.get("mensaje") or "")
        if "token" in message.lower() or "usuario" in message.lower():
            raise MeteoChileAuthError(message)
        raise MeteoChileStationError(
            message or str(data.get("error") or "") or "No station data"
        )
    if not station.get("nombreEstacion"):
        raise MeteoChileStationError("No station data")
    return data
