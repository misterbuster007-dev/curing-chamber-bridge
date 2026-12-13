"""Curing Chamber RPC client and Home Assistant sensor normalization."""

import asyncio
import math

import aiohttp

DOMAIN = "curing_chamber_bridge"
RPC = "https://oyczcgimdegxnlvlqqww.supabase.co/rest/v1/rpc/"
KEY = "sb_publishable_P2BIuNfKbHbR3bq-oo2bqw_KV7a681s"


async def rpc(session, method, data):
    async with asyncio.timeout(10):
        async with session.post(
            RPC + method, json=data, headers={"apikey": KEY}, allow_redirects=False
        ) as response:
            response.raise_for_status()
            return await response.json()


def inventory(states):
    """Match the standalone bridge's sensor payload."""
    sample = []
    for state in sorted(states, key=lambda item: item.entity_id):
        if not state.entity_id.startswith("sensor."):
            continue
        kind = state.attributes.get("device_class")
        unit = state.attributes.get("unit_of_measurement")
        if not (
            (kind == "temperature" and unit in ("°C", "°F"))
            or (kind == "humidity" and unit == "%")
        ):
            continue
        try:
            value = float(state.state)
            if not math.isfinite(value):
                value = None
        except (ValueError, TypeError):
            value = None
        if value is not None and unit == "°F":
            value = round((value - 32) * 5 / 9, 2)
        sample.append({
            "id": state.entity_id,
            "kind": kind,
            "name": state.name,
            "value": value,
            "measuredAt": state.last_updated.isoformat(),
        })
        if len(sample) == 64:
            break
    return sample
