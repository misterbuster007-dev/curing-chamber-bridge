"""Publish Home Assistant telemetry while the paired entry is loaded."""

import asyncio
import logging
from time import monotonic

import aiohttp

from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import inventory, rpc

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry):
    session = async_get_clientsession(hass)
    writer = entry.data["writer"]

    async def publish():
        previous = None
        last_sent = 0.0
        failed = False
        while True:
            sample = inventory(hass.states.async_all("sensor"))
            if sample != previous or monotonic() - last_sent >= 60:
                try:
                    ok = await rpc(
                        session, "publish_home_assistant_sensors",
                        {"token": writer, "sample": sample},
                    )
                    if ok is not True:
                        raise ValueError("Publish rejected")
                except (aiohttp.ClientError, TimeoutError, ValueError):
                    if not failed:
                        _LOGGER.warning("Curing Chamber publish failed; retrying automatically")
                    failed = True
                else:
                    previous = sample
                    last_sent = monotonic()
                    if failed:
                        _LOGGER.info("Curing Chamber publishing resumed")
                    failed = False
            await asyncio.sleep(10)

    entry.runtime_data = entry.async_create_background_task(hass, publish(), "curing_chamber_publish")
    return True


async def async_unload_entry(hass, entry):
    task = entry.runtime_data
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    return True
