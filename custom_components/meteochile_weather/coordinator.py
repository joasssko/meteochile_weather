"""DataUpdateCoordinator for MeteoChile Weather."""
import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import MeteoChileApiError, async_fetch_station
from .const import DOMAIN, CONF_STATION_ID, CONF_EMAIL, CONF_TOKEN, DEFAULT_SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

class MeteoChileCoordinator(DataUpdateCoordinator):
    """Class to manage fetching data from the API."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize."""
        self.station_id = entry.data[CONF_STATION_ID]
        self.email = entry.data[CONF_EMAIL]
        self.token = entry.data[CONF_TOKEN]
        self.session = async_get_clientsession(hass)

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )

    async def _async_update_data(self):
        """Fetch data from API endpoint."""
        try:
            data = await async_fetch_station(
                self.session, self.station_id, self.email, self.token
            )
        except MeteoChileApiError as err:
            # The message never contains the URL, email or token.
            raise UpdateFailed(f"Error communicating with API: {err}") from err
        return self._parse_data(data)

    def _parse_data(self, data: dict) -> dict:
        """Parse the API response."""
        datos_estacion = data.get("datosEstacion", {})
        valores = data.get("datos", {}).get("valoresMasRecientes", {})
        
        result = {
            "station_name": datos_estacion.get("nombreEstacion"),
            "latitude": datos_estacion.get("latitud"),
            "longitude": datos_estacion.get("longitud"),
            "temperatura": valores.get("temperatura"),
            "humedadRelativa": valores.get("humedadRelativa"),
            "aguaCaida6Horas": valores.get("aguaCaida6Horas"),
            "aguaCaida24Horas": valores.get("aguaCaida24Horas"),
            "momento": valores.get("momento"),
        }
        
        return result
