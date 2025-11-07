from collections.abc import Callable, Mapping
from uuid import uuid4

import pytest
from fastapi import status
from httpx import AsyncClient, QueryParams
from sqlalchemy.ext.asyncio import AsyncSession

from device_monitor.database.models import Device
from device_monitor.schemas import DeviceDB
from tests.constants import MANY_DEVICES_PATH, SINGLE_DEVICE_PATH


async def test_successful_read_all_devices(
    api_client: AsyncClient,
    fill_device_batch: Callable[..., list[Device]],
    postgres_session: AsyncSession,
) -> None:
    devices = fill_device_batch()
    postgres_session.add_all(devices)
    await postgres_session.commit()

    response = await api_client.get(MANY_DEVICES_PATH)
    assert response.status_code == status.HTTP_200_OK
    assert len(devices) == len(response.json())


async def test_successful_read_device_by_id(
    api_client: AsyncClient,
    fill_device_with_related_batteries: Callable[..., Device],
    postgres_session: AsyncSession,
) -> None:
    device = fill_device_with_related_batteries()
    postgres_session.add(device)
    expected = DeviceDB.model_validate(device).model_dump(exclude={"id"})
    await postgres_session.commit()

    batteries = expected["batteries"]
    for i in range(len(batteries)):
        batteries[i]["id"] = str(batteries[i]["id"])

    response = await api_client.get(
        SINGLE_DEVICE_PATH,
        params=QueryParams(device_id=device.id),
    )

    assert response.status_code == status.HTTP_200_OK
    response_data = response.json()
    assert response_data.pop("id") == str(device.id)
    assert response_data == expected


async def test_failed_read_device_by_non_existent_id(
    api_client: AsyncClient,
    fill_device_batch: Callable[..., list[Device]],
    postgres_session: AsyncSession,
) -> None:
    postgres_session.add_all(fill_device_batch())
    await postgres_session.commit()

    response = await api_client.get(
        SINGLE_DEVICE_PATH,
        params=QueryParams(device_id=uuid4()),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.parametrize(
    ("test_id", "expected"),
    [
        (
            "invalid-id",
            {
                "detail": [
                    {
                        "type": "uuid_parsing",
                        "loc": ["query", "device_id"],
                        "msg": (
                            "Input should be a valid UUID, invalid character: "
                            "expected an optional prefix of `urn:uuid:` "
                            "followed by [0-9a-fA-F-], found `i` at 1"
                        ),
                        "input": "invalid-id",
                        "ctx": {
                            "error": (
                                "invalid character: expected an optional "
                                "prefix of `urn:uuid:` followed by "
                                "[0-9a-fA-F-], found `i` at 1"
                            ),
                        },
                    },
                ],
            },
        ),
        (
            "",
            {
                "detail": [
                    {
                        "type": "uuid_parsing",
                        "loc": ["query", "device_id"],
                        "msg": (
                            "Input should be a valid UUID, invalid length: "
                            "expected length 32 for simple format, found 0"
                        ),
                        "input": "",
                        "ctx": {
                            "error": (
                                "invalid length: expected length 32 for "
                                "simple format, found 0"
                            ),
                        },
                    },
                ],
            },
        ),
        (
            42,
            {
                "detail": [
                    {
                        "type": "uuid_parsing",
                        "loc": ["query", "device_id"],
                        "msg": (
                            "Input should be a valid UUID, invalid length: "
                            "expected length 32 for simple format, found 2"
                        ),
                        "input": "42",
                        "ctx": {
                            "error": (
                                "invalid length: expected length 32 for "
                                "simple format, found 2"
                            ),
                        },
                    },
                ],
            },
        ),
    ],
)
async def test_failed_read_device_by_invalid_id(
    api_client: AsyncClient,
    fill_device_batch: Callable[..., list[Device]],
    postgres_session: AsyncSession,
    test_id: str | int,
    expected: list[Mapping[str, str | list[str] | Mapping[str, str]]],
) -> None:
    postgres_session.add_all(fill_device_batch())
    await postgres_session.commit()

    response = await api_client.get(
        SINGLE_DEVICE_PATH,
        params=QueryParams(device_id=test_id),
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json() == expected
