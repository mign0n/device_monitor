from collections.abc import Callable
from uuid import uuid4

from fastapi import status
from httpx import AsyncClient, QueryParams
from sqlalchemy.ext.asyncio import AsyncSession

from device_monitor.database.models import Battery, Device
from device_monitor.schemas import (
    BatteryCreate,
    DeviceCreate,
)
from tests.constants import SINGLE_BATTERY_PATH


async def test_successful_update_battery_except_its_device(
    api_client: AsyncClient,
    fill_battery: Callable[..., Battery],
    postgres_session: AsyncSession,
) -> None:
    battery = fill_battery()
    postgres_session.add(battery)
    await postgres_session.commit()

    request_data = {
        "name": "Delta DTM 1265 L",
        "voltage": 12,
        "residual_capacity": 65,
        "lifespan": 150,
    }

    response = await api_client.patch(
        SINGLE_BATTERY_PATH,
        json=request_data,
        params=QueryParams(battery_id=battery.id),
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {
        **request_data,
        "id": str(battery.id),
        "device": battery.device,
    }


async def test_successful_update_battery_device(
    api_client: AsyncClient,
    fill_battery: Callable[..., Battery],
    fill_device: Callable[..., Device],
    postgres_session: AsyncSession,
) -> None:
    battery = fill_battery()
    device = fill_device()
    postgres_session.add_all((battery, device))
    await postgres_session.commit()

    assert battery.device != device

    device_id = str(device.id)
    request_data = {
        "lifespan": 150,
        "device_id": device_id,
    }

    response = await api_client.patch(
        SINGLE_BATTERY_PATH,
        json=request_data,
        params=QueryParams(battery_id=battery.id),
    )
    assert response.status_code == status.HTTP_200_OK
    response_data = response.json()
    assert response_data.get("device").pop("id") == device_id

    expected_battery_data = BatteryCreate.model_validate(battery).model_dump()
    request_data.pop("device_id")
    expected_battery_data.update(request_data)

    assert response_data == {
        **expected_battery_data,
        "id": str(battery.id),
        "device": DeviceCreate.model_validate(device).model_dump(),
    }


async def test_failed_update_non_existent_battery(
    api_client: AsyncClient,
) -> None:
    response = await api_client.patch(
        SINGLE_BATTERY_PATH,
        json={
            "name": "Delta DTM 1265 L",
            "voltage": 12,
            "residual_capacity": 65,
            "lifespan": 150,
        },
        params=QueryParams(battery_id=uuid4()),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND


async def test_failed_update_battery_with_invalid_data(
    api_client: AsyncClient,
    fill_battery: Callable[..., Battery],
) -> None:
    response = await api_client.patch(
        SINGLE_BATTERY_PATH,
        json={
            "name": 42,
            "voltage": -12,
            "residual_capacity": -65,
            "lifespan": -0.3,
        },
        params=QueryParams(battery_id=fill_battery().id),
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json().get("detail") == [
        {
            "type": "string_type",
            "loc": ["body", "name"],
            "msg": "Input should be a valid string",
            "input": 42,
        },
        {
            "type": "greater_than_equal",
            "loc": ["body", "voltage"],
            "msg": "Input should be greater than or equal to 0",
            "input": -12,
            "ctx": {"ge": 0.0},
        },
        {
            "type": "greater_than_equal",
            "loc": ["body", "residual_capacity"],
            "msg": "Input should be greater than or equal to 0",
            "input": -65,
            "ctx": {"ge": 0.0},
        },
        {
            "type": "greater_than_equal",
            "loc": ["body", "lifespan"],
            "msg": "Input should be greater than or equal to 0",
            "input": -0.3,
            "ctx": {"ge": 0.0},
        },
    ]


async def test_failed_update_battery_with_non_existent_device(
    api_client: AsyncClient,
    fill_battery: Callable[..., Battery],
) -> None:
    response = await api_client.patch(
        SINGLE_BATTERY_PATH,
        json={"device_id": str(uuid4())},
        params=QueryParams(battery_id=fill_battery().id),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND


async def test_failed_update_battery_with_invalid_id_format(
    api_client: AsyncClient,
) -> None:
    response = await api_client.patch(
        SINGLE_BATTERY_PATH,
        json={"name": "Delta DTM 1265 L"},
        params=QueryParams(battery_id="invalid-id"),
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json().get("detail") == [
        {
            "type": "uuid_parsing",
            "loc": ["query", "battery_id"],
            "msg": (
                "Input should be a valid UUID, invalid character: expected an "
                "optional prefix of `urn:uuid:` followed by [0-9a-fA-F-], "
                "found `i` at 1"
            ),
            "input": "invalid-id",
            "ctx": {
                "error": (
                    "invalid character: expected an optional prefix of "
                    "`urn:uuid:` followed by [0-9a-fA-F-], found `i` at 1"
                ),
            },
        },
    ]


async def test_failed_update_battery_with_invalid_device_id_format(
    api_client: AsyncClient,
    fill_battery: Callable[..., Battery],
) -> None:
    response = await api_client.patch(
        SINGLE_BATTERY_PATH,
        json={"device_id": "invalid-id"},
        params=QueryParams(battery_id=fill_battery().id),
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json().get("detail") == [
        {
            "type": "uuid_parsing",
            "loc": ["body", "device_id"],
            "msg": (
                "Input should be a valid UUID, invalid character: expected an "
                "optional prefix of `urn:uuid:` followed by [0-9a-fA-F-], "
                "found `i` at 1"
            ),
            "input": "invalid-id",
            "ctx": {
                "error": (
                    "invalid character: expected an optional prefix of "
                    "`urn:uuid:` followed by [0-9a-fA-F-], found `i` at 1"
                ),
            },
        },
    ]


async def test_failed_connect_battery_to_device_due_to_exceeding_the_limit(
    api_client: AsyncClient,
    fill_battery: Callable[..., Battery],
    fill_device_with_related_batteries: Callable[..., Device],
    postgres_session: AsyncSession,
) -> None:
    battery = fill_battery()
    device = fill_device_with_related_batteries()
    postgres_session.add_all((battery, device))
    await postgres_session.commit()

    response = await api_client.patch(
        SINGLE_BATTERY_PATH,
        json={"device_id": str(device.id)},
        params=QueryParams(battery_id=battery.id),
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
