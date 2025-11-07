from collections.abc import Callable, Mapping
from uuid import uuid4

import pytest
from fastapi import status
from httpx import AsyncClient, QueryParams
from sqlalchemy.ext.asyncio import AsyncSession

from device_monitor.database.models import Battery
from device_monitor.schemas import (
    BatteryDB,
)
from tests.constants import MANY_BATTERIES_PATH, SINGLE_BATTERY_PATH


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

    response = await api_client.get(MANY_BATTERIES_PATH)
    assert response.status_code == status.HTTP_200_OK
    assert len(batteries) == len(response.json())


async def test_successful_read_battery_by_id(
    api_client: AsyncClient,
    fill_battery: Callable[..., Battery],
    postgres_session: AsyncSession,
) -> None:
    battery = fill_battery()
    postgres_session.add(battery)
    await postgres_session.commit()

    response = await api_client.get(
        SINGLE_BATTERY_PATH,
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
        SINGLE_BATTERY_PATH,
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
        SINGLE_BATTERY_PATH,
        params=QueryParams(battery_id=test_id),
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json().get("detail") == expected
