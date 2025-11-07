from collections.abc import Callable, Mapping
from uuid import uuid4

import pytest
from fastapi import status
from httpx import AsyncClient, QueryParams
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from device_monitor.database.models import Battery
from device_monitor.schemas import (
    BatteryDB,
)
from tests.constants import SINGLE_BATTERY_PATH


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
        SINGLE_BATTERY_PATH,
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
        SINGLE_BATTERY_PATH,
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
        SINGLE_BATTERY_PATH,
        params=QueryParams(battery_id=test_id),
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json().get("detail") == expected


async def test_failed_delete_battery_without_passing_id(
    api_client: AsyncClient,
) -> None:
    response = await api_client.delete(SINGLE_BATTERY_PATH)
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json().get("detail") == [
        {
            "type": "missing",
            "loc": ["query", "battery_id"],
            "msg": "Field required",
            "input": None,
        },
    ]
