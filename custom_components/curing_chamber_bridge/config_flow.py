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
        return await self._async_pair("user", user_input)

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        return await self._async_pair("reauth_confirm", user_input)

    async def _async_pair(self, step_id, user_input):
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
                        if step_id == "reauth_confirm":
                            return self.async_update_reload_and_abort(
                                self._get_reauth_entry(), data_updates={"writer": writer}
                            )
                        return self.async_create_entry(
                            title="Charcuterie Hub Bridge", data={"writer": writer}
                        )
                    errors["code"] = "invalid_code"
        return self.async_show_form(
            step_id=step_id, data_schema=vol.Schema({vol.Required("code"): str}), errors=errors
        )
