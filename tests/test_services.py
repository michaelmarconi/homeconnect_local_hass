"""Tests for the set_start_in and set_finish_in services."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, Mock

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeconnect_websocket.errors import CodeResponsError

from custom_components.homeconnect_ws.const import DOMAIN

from . import setup_config_entry
from .const import CONFIG_ENTRIES

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeconnect_websocket.testutils import MockAppliance

SERVICES = [
    ("set_start_in", "start_in", "BSH.Common.Option.StartInRelative"),
    ("set_finish_in", "finish_in", "BSH.Common.Option.FinishInRelative"),
]


def _device_id(hass: HomeAssistant) -> str:
    devices = dr.async_get(hass).devices.values()
    return next(d.id for d in devices if any(i[0] == DOMAIN for i in d.identifiers))


@pytest.mark.parametrize(("service", "field", "key"), SERVICES)
async def test_service_sets_the_relative_time(
    hass: HomeAssistant,
    mock_appliance: MockAppliance,
    service: str,
    field: str,
    key: str,
) -> None:
    """The service writes the duration, in seconds, to the appliance option."""
    option = Mock(set_value=AsyncMock())
    assert await setup_config_entry(hass, CONFIG_ENTRIES[0])
    mock_appliance.entities[key] = option

    await hass.services.async_call(
        DOMAIN,
        service,
        {"device_id": _device_id(hass), field: {"hours": 1, "minutes": 40}},
        blocking=True,
    )

    option.set_value.assert_awaited_once_with(6000)


@pytest.mark.parametrize(("service", "field", "key"), SERVICES)
async def test_service_reports_an_appliance_error(
    hass: HomeAssistant,
    mock_appliance: MockAppliance,
    service: str,
    field: str,
    key: str,
) -> None:
    """An error answer from the appliance reaches the caller."""
    option = Mock(set_value=AsyncMock(side_effect=CodeResponsError(400, "/ro/values")))
    assert await setup_config_entry(hass, CONFIG_ENTRIES[0])
    mock_appliance.entities[key] = option

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            service,
            {"device_id": _device_id(hass), field: {"minutes": 5}},
            blocking=True,
        )
