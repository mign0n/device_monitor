from factory.alchemy import SQLAlchemyModelFactory
from faker import Faker

from device_monitor.database.models import Battery

fake = Faker()


class BatteryFactory(SQLAlchemyModelFactory):  # type: ignore [type-arg]
    """Factory for creating batteries.

    Attributes:
        name:
        voltage:
        residual_capacity:
        lifespan:
    """

    name = fake.company()
    voltage = fake.pyfloat(
        left_digits=2,
        right_digits=2,
        positive=True,
    )
    residual_capacity = fake.pyfloat(
        left_digits=2,
        right_digits=2,
        positive=True,
    )
    lifespan = fake.pyfloat(
        left_digits=2,
        right_digits=2,
        positive=True,
    )

    class Meta:
        model = Battery
