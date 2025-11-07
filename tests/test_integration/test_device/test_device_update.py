from collections.abc import Callable, Mapping
from uuid import uuid4

import pytest
from fastapi import status
from httpx import AsyncClient, QueryParams
from sqlalchemy.ext.asyncio import AsyncSession

from device_monitor.database.models import Device
from tests.constants import SINGLE_DEVICE_PATH


async def test_successful_update_device(
    api_client: AsyncClient,
    fill_device: Callable[..., Device],
    postgres_session: AsyncSession,
) -> None:
    device = fill_device()
    postgres_session.add(device)
    await postgres_session.commit()

    request_data = {
        "name": "MKA4",
        "firmware_version": "1.1.2",
        "status": True,
    }

    response = await api_client.patch(
        SINGLE_DEVICE_PATH,
        json=request_data,
        params=QueryParams(device_id=device.id),
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {
        **request_data,
        "id": str(device.id),
        "batteries": [],
    }


async def test_failed_update_non_existent_device(
    api_client: AsyncClient,
) -> None:
    request_data = {
        "name": "MKA4",
        "firmware_version": "1.1.2",
        "status": True,
    }

    response = await api_client.patch(
        SINGLE_DEVICE_PATH,
        json=request_data,
        params=QueryParams(device_id=uuid4()),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND


async def test_failed_update_device_with_invalid_data(
    api_client: AsyncClient,
    fill_device: Callable[..., Device],
) -> None:
    request_data = {
        "name": 42,
        "firmware_version": 0,
        "status": None,
    }

    response = await api_client.patch(
        SINGLE_DEVICE_PATH,
        json=request_data,
        params=QueryParams(device_id=fill_device().id),
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json() == {
        "detail": [
            {
                "type": "string_type",
                "loc": ["body", "name"],
                "msg": "Input should be a valid string",
                "input": 42,
            },
            {
                "type": "string_type",
                "loc": ["body", "firmware_version"],
                "msg": "Input should be a valid string",
                "input": 0,
            },
            {
                "type": "bool_type",
                "loc": ["body", "status"],
                "msg": "Input should be a valid boolean",
                "input": None,
            },
        ]
    }


@pytest.mark.parametrize(
    ("test_body", "expected"),
    [
        (
            None,
            {
                "detail": [
                    {
                        "type": "missing",
                        "loc": ["body"],
                        "msg": "Field required",
                        "input": None,
                    }
                ],
            },
        ),
        (
            {},
            {
                "detail": [
                    {
                        "type": "missing",
                        "loc": ["body", "name"],
                        "msg": "Field required",
                        "input": {},
                    },
                    {
                        "type": "missing",
                        "loc": ["body", "firmware_version"],
                        "msg": "Field required",
                        "input": {},
                    },
                ],
            },
        ),
    ],
)
async def test_failed_update_device_with_empty_body(
    api_client: AsyncClient,
    fill_device: Callable[..., Device],
    test_body: Mapping[None, None] | None,
    expected: Mapping[str, str | list[str] | Mapping[str, str]],
) -> None:
    response = await api_client.patch(
        SINGLE_DEVICE_PATH,
        json=test_body,
        params=QueryParams(device_id=fill_device().id),
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json() == expected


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
async def test_failed_update_device_by_invalid_id(
    api_client: AsyncClient,
    test_id: str | int,
    expected: list[Mapping[str, str | list[str] | Mapping[str, str]]],
) -> None:
    response = await api_client.get(
        SINGLE_DEVICE_PATH,
        params=QueryParams(device_id=test_id),
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json() == expected
