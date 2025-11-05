from collections.abc import Callable, Mapping
from uuid import uuid4

import pytest
from fastapi import status
from httpx import AsyncClient, QueryParams
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from device_monitor.database.models import Battery, Device
from device_monitor.schemas import (
    BatteryCreate,
    BatteryDB,
    DeviceCreate,
)


async def test_page_not_found(api_client: AsyncClient) -> None:
    response = await api_client.get("/not-existent-page")
    assert response.status_code == status.HTTP_404_NOT_FOUND


async def test_successful_read_all_batteries(
    api_client: AsyncClient,
    fill_battery_batch: Callable[..., list[Battery]],
    postgres_session: AsyncSession,
) -> None:
    batteries = fill_battery_batch()
    postgres_session.add_all(batteries)
    await postgres_session.commit()

    response = await api_client.get("/batteries")
    assert response.status_code == status.HTTP_200_OK
    assert len(batteries) == len(response.json())


async def test_successful_add_battery(api_client: AsyncClient) -> None:
    request_data = {
        "name": "Delta DTM 1265 L",
        "voltage": 12,
        "residual_capacity": 65,
        "lifespan": 150,
    }
    response = await api_client.post("/battery", json=request_data)
    assert response.status_code == status.HTTP_200_OK
    response_data = response.json()
    assert "id" in response_data
    response_data.pop("id")
    assert "device" in response_data
    response_data.pop("device")
    assert response_data == request_data


async def test_failed_add_battery_with_invalid_fields(
    api_client: AsyncClient,
) -> None:
    response = await api_client.post(
        "/battery",
        json={
            "name": 42,
            "voltage": -12,
            "residual_capacity": -65,
            "lifespan": -0.3,
        },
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


async def test_failed_add_battery_with_empty_body(
    api_client: AsyncClient,
) -> None:
    response = await api_client.post(
        "/battery",
        json={},
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json().get("detail") == [
        {
            "type": "missing",
            "loc": ["body", "name"],
            "msg": "Field required",
            "input": {},
        },
        {
            "type": "missing",
            "loc": ["body", "voltage"],
            "msg": "Field required",
            "input": {},
        },
        {
            "type": "missing",
            "loc": ["body", "residual_capacity"],
            "msg": "Field required",
            "input": {},
        },
        {
            "type": "missing",
            "loc": ["body", "lifespan"],
            "msg": "Field required",
            "input": {},
        },
    ]


async def test_successful_read_battery_by_id(
    api_client: AsyncClient,
    fill_battery: Callable[..., Battery],
    postgres_session: AsyncSession,
) -> None:
    battery = fill_battery()
    postgres_session.add(battery)
    await postgres_session.commit()

    response = await api_client.get(
        "/battery",
        params=QueryParams(battery_id=battery.id),
    )
    assert response.status_code == status.HTTP_200_OK
    response_data = response.json()
    assert response_data.pop("id") == str(battery.id)
    assert response_data == BatteryDB.model_validate(battery).model_dump(
        exclude={"id"},
    )


async def test_failed_read_battery_by_non_existent_id(
    api_client: AsyncClient,
    fill_battery_batch: Callable[..., list[Battery]],
    postgres_session: AsyncSession,
) -> None:
    postgres_session.add_all(fill_battery_batch())
    await postgres_session.commit()

    response = await api_client.get(
        "/battery",
        params=QueryParams(battery_id=uuid4()),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.parametrize(
    ("test_id", "expected"),
    [
        (
            "invalid-id",
            [
                {
                    "type": "uuid_parsing",
                    "loc": ["query", "battery_id"],
                    "msg": (
                        "Input should be a valid UUID, invalid character: "
                        "expected an optional prefix of `urn:uuid:` followed "
                        "by [0-9a-fA-F-], found `i` at 1"
                    ),
                    "input": "invalid-id",
                    "ctx": {
                        "error": (
                            "invalid character: expected an optional prefix "
                            "of `urn:uuid:` followed by [0-9a-fA-F-], found "
                            "`i` at 1"
                        ),
                    },
                },
            ],
        ),
        (
            "",
            [
                {
                    "type": "uuid_parsing",
                    "loc": ["query", "battery_id"],
                    "msg": (
                        "Input should be a valid UUID, invalid length: "
                        "expected length 32 for simple format, found 0"
                    ),
                    "input": "",
                    "ctx": {
                        "error": (
                            "invalid length: expected length 32 for simple "
                            "format, found 0"
                        ),
                    },
                },
            ],
        ),
        (
            42,
            [
                {
                    "type": "uuid_parsing",
                    "loc": ["query", "battery_id"],
                    "msg": (
                        "Input should be a valid UUID, invalid length: "
                        "expected length 32 for simple format, found 2"
                    ),
                    "input": "42",
                    "ctx": {
                        "error": (
                            "invalid length: expected length 32 for simple "
                            "format, found 2"
                        ),
                    },
                },
            ],
        ),
    ],
)
async def test_failed_read_battery_by_invalid_id(
    api_client: AsyncClient,
    fill_battery_batch: Callable[..., list[Battery]],
    postgres_session: AsyncSession,
    test_id: str | int,
    expected: list[Mapping[str, str | list[str] | Mapping[str, str]]],
) -> None:
    postgres_session.add_all(fill_battery_batch())
    await postgres_session.commit()

    response = await api_client.get(
        "/battery",
        params=QueryParams(battery_id=test_id),
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json().get("detail") == expected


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
        "/battery",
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
        "/battery",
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
        "/battery",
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
        "/battery",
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
        "/battery",
        json={"device_id": str(uuid4())},
        params=QueryParams(battery_id=fill_battery().id),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND


async def test_failed_update_battery_with_invalid_id_format(
    api_client: AsyncClient,
) -> None:
    response = await api_client.patch(
        "/battery",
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
        "/battery",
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
        "/battery",
        json={"device_id": str(device.id)},
        params=QueryParams(battery_id=battery.id),
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST


async def test_successful_delete_battery(
    api_client: AsyncClient,
    fill_battery_batch: Callable[..., list[Battery]],
    postgres_session: AsyncSession,
) -> None:
    batteries = fill_battery_batch()
    postgres_session.add_all(batteries)
    await postgres_session.commit()

    battery_to_delete, *_ = batteries
    response = await api_client.delete(
        "/battery",
        params=QueryParams(battery_id=battery_to_delete.id),
    )
    assert response.status_code == status.HTTP_200_OK
    response_data = response.json()
    assert response_data.pop("id") == str(battery_to_delete.id)
    assert response_data == BatteryDB.model_validate(
        battery_to_delete,
    ).model_dump(exclude={"id"})
    db_batteries = await postgres_session.execute(select(Battery))
    assert len(batteries) - len(db_batteries.scalars().all()) == 1


async def test_failed_delete_non_existent_battery(
    api_client: AsyncClient,
    fill_battery_batch: Callable[..., list[Battery]],
    postgres_session: AsyncSession,
) -> None:
    batteries = fill_battery_batch()
    postgres_session.add_all(batteries)
    await postgres_session.commit()

    response = await api_client.delete(
        "/battery",
        params=QueryParams(battery_id=uuid4()),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND
    db_batteries = await postgres_session.execute(select(Battery))
    assert len(batteries) == len(db_batteries.scalars().all())


@pytest.mark.parametrize(
    ("test_id", "expected"),
    [
        (
            "invalid-id",
            [
                {
                    "type": "uuid_parsing",
                    "loc": ["query", "battery_id"],
                    "msg": (
                        "Input should be a valid UUID, invalid character: "
                        "expected an optional prefix of `urn:uuid:` followed "
                        "by [0-9a-fA-F-], found `i` at 1"
                    ),
                    "input": "invalid-id",
                    "ctx": {
                        "error": (
                            "invalid character: expected an optional prefix "
                            "of `urn:uuid:` followed by [0-9a-fA-F-], found "
                            "`i` at 1"
                        ),
                    },
                },
            ],
        ),
        (
            "",
            [
                {
                    "type": "uuid_parsing",
                    "loc": ["query", "battery_id"],
                    "msg": (
                        "Input should be a valid UUID, invalid length: "
                        "expected length 32 for simple format, found 0"
                    ),
                    "input": "",
                    "ctx": {
                        "error": (
                            "invalid length: expected length 32 for simple "
                            "format, found 0"
                        ),
                    },
                },
            ],
        ),
        (
            42,
            [
                {
                    "type": "uuid_parsing",
                    "loc": ["query", "battery_id"],
                    "msg": (
                        "Input should be a valid UUID, invalid length: "
                        "expected length 32 for simple format, found 2"
                    ),
                    "input": "42",
                    "ctx": {
                        "error": (
                            "invalid length: expected length 32 for simple "
                            "format, found 2"
                        ),
                    },
                },
            ],
        ),
    ],
)
async def test_failed_delete_battery_by_invalid_id_format(
    api_client: AsyncClient,
    test_id: str | int,
    expected: list[Mapping[str, str | list[str] | Mapping[str, str]]],
) -> None:
    response = await api_client.delete(
        "/battery",
        params=QueryParams(battery_id=test_id),
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json().get("detail") == expected


async def test_failed_delete_battery_without_passing_id(
    api_client: AsyncClient,
) -> None:
    response = await api_client.delete("/battery")
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json().get("detail") == [
        {
            "type": "missing",
            "loc": ["query", "battery_id"],
            "msg": "Field required",
            "input": None,
        },
    ]
