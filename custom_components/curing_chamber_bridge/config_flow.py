"""Pair the integration from Home Assistant's setup dialog."""

from uuid import UUID

import aiohttp
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import DOMAIN, rpc


class CuringChamberConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        errors = {}
        if user_input is not None:
            try:
                code = str(UUID(user_input["code"].strip()))
            except ValueError:
                errors["code"] = "invalid_code"
            else:
                try:
                    writer = await rpc(
                        async_get_clientsession(self.hass),
                        "register_home_assistant_bridge",
                        {"code": code},
                    )
                except aiohttp.ClientResponseError as error:
                    errors["base"] = "invalid_code" if error.status in (400, 404) else "cannot_connect"
                except (aiohttp.ClientError, TimeoutError, ValueError):
                    errors["base"] = "cannot_connect"
                else:
                    if isinstance(writer, str) and writer:
                        return self.async_create_entry(
                            title="Curing Chamber", data={"writer": writer}
                        )
                    errors["code"] = "invalid_code"
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required("code"): str}), errors=errors
        )
