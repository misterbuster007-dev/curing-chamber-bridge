"""Publish Home Assistant telemetry while the paired entry is loaded."""

import asyncio
import logging
from time import monotonic

import aiohttp

from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import inventory, rpc

_LOGGER = logging.getLogger(__name__)
_CHECK_INTERVAL = 10
_MAX_RETRY_DELAY = 180


async def async_setup_entry(hass, entry):
    session = async_get_clientsession(hass)
    writer = entry.data["writer"]

    async def publish():
        previous = None
        last_sent = 0.0
        retry_delay = _CHECK_INTERVAL
        while True:
            sample = inventory(hass.states.async_all("sensor"))
            if sample != previous or monotonic() - last_sent >= 60:
                try:
                    ok = await rpc(
                        session, "publish_home_assistant_sensors",
                        {"token": writer, "sample": sample},
                    )
                    if ok is False:
                        entry.async_start_reauth(hass)
                        return
                    if ok is not True:
                        raise ValueError("Unexpected publish response")
                except (aiohttp.ClientError, TimeoutError, ValueError) as error:
                    if isinstance(error, aiohttp.ClientResponseError) and error.status in (401, 403):
                        entry.async_start_reauth(hass)
                        return
                    if retry_delay == _CHECK_INTERVAL:
                        _LOGGER.warning("Curing Chamber publish failed; retrying automatically")
                    await asyncio.sleep(retry_delay)
                    retry_delay = min(retry_delay * 2, _MAX_RETRY_DELAY)
                    continue
                else:
                    previous = sample
                    last_sent = monotonic()
                    if retry_delay != _CHECK_INTERVAL:
                        _LOGGER.info("Curing Chamber publishing resumed")
                    retry_delay = _CHECK_INTERVAL
            await asyncio.sleep(_CHECK_INTERVAL)

    entry.runtime_data = entry.async_create_background_task(hass, publish(), "curing_chamber_publish")
    return True


async def async_unload_entry(hass, entry):
    task = entry.runtime_data
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    return True
