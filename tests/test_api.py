from collections.abc import Callable

from fastapi import status
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from device_monitor.database.models import Battery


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
