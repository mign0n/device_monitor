from collections.abc import Mapping

import pytest
from fastapi import status
from httpx import AsyncClient

from tests.constants import SINGLE_DEVICE_PATH


async def test_successful_add_device(api_client: AsyncClient) -> None:
    request_data = {
        "name": "MKA4",
        "firmware_version": "1.1.2",
        "status": True,
    }
    response = await api_client.post(SINGLE_DEVICE_PATH, json=request_data)
    assert response.status_code == status.HTTP_200_OK
    response_data = response.json()
    assert "id" in response_data
    response_data.pop("id")
    assert "batteries" in response_data
    assert isinstance(response_data.pop("batteries"), list)
    assert response_data == request_data


async def test_failed_add_device_with_invalid_fields(
    api_client: AsyncClient,
) -> None:
    response = await api_client.post(
        SINGLE_DEVICE_PATH,
        json={
            "name": 42,
            "firmware_version": 0,
            "status": None,
        },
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
async def test_failed_add_device_with_empty_body(
    api_client: AsyncClient,
    test_body: Mapping[None, None] | None,
    expected: Mapping[str, str | list[str] | Mapping[str, str]],
) -> None:
    response = await api_client.post(
        SINGLE_DEVICE_PATH,
        json=test_body,
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json() == expected
