from fastapi import status
from httpx import AsyncClient

from tests.constants import SINGLE_BATTERY_PATH


async def test_successful_add_battery(api_client: AsyncClient) -> None:
    request_data = {
        "name": "Delta DTM 1265 L",
        "voltage": 12,
        "residual_capacity": 65,
        "lifespan": 150,
    }
    response = await api_client.post(SINGLE_BATTERY_PATH, json=request_data)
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
        SINGLE_BATTERY_PATH,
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
        SINGLE_BATTERY_PATH,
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
