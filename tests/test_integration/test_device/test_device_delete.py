from collections.abc import Callable, Mapping
from uuid import uuid4

import pytest
from fastapi import status
from httpx import AsyncClient, QueryParams
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from device_monitor.database.models import Device
from tests.constants import SINGLE_DEVICE_PATH


async def test_successful_delete_device(
    api_client: AsyncClient,
    fill_device_batch: Callable[..., list[Device]],
    postgres_session: AsyncSession,
) -> None:
    devices = fill_device_batch()
    postgres_session.add_all(devices)
    await postgres_session.commit()

    device_to_delete, *_ = devices
    response = await api_client.delete(
        SINGLE_DEVICE_PATH,
        params=QueryParams(device_id=device_to_delete.id),
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.json().pop("id") == str(device_to_delete.id)
    db_devices = await postgres_session.execute(select(Device))
    assert len(devices) - len(db_devices.scalars().all()) == 1


async def test_failed_delete_non_existent_device(
    api_client: AsyncClient,
    fill_device_batch: Callable[..., list[Device]],
    postgres_session: AsyncSession,
) -> None:
    devices = fill_device_batch()
    postgres_session.add_all(devices)
    await postgres_session.commit()

    response = await api_client.delete(
        SINGLE_DEVICE_PATH,
        params=QueryParams(device_id=uuid4()),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND
    db_devices = await postgres_session.execute(select(Device))
    assert len(devices) == len(db_devices.scalars().all())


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
async def test_failed_delete_device_by_invalid_id_format(
    api_client: AsyncClient,
    test_id: str | int,
    expected: list[Mapping[str, str | list[str] | Mapping[str, str]]],
) -> None:
    response = await api_client.delete(
        SINGLE_DEVICE_PATH,
        params=QueryParams(device_id=test_id),
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json() == expected
