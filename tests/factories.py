from typing import TypeVar

from faker import Faker
from polyfactory import Use
from polyfactory.factories.sqlalchemy_factory import SQLAlchemyFactory

from device_monitor.database.models import Battery, Device
from device_monitor.validators import MAX_BATTERIES_PER_DEVICE

T = TypeVar("T")


class BaseFactory(SQLAlchemyFactory[T]):
    """Base Factory for creating things.

    Attributes:
        __is_base_factory__: Flag dictating whether the factory is a 'base'
            factory.
        __set_foreign_keys__: Consider columns with foreign keys as a field
            or not.
        __set_relationships__: Consider relationships property as a model
            field or not.
    """

    __is_base_factory__ = True
    __set_foreign_keys__ = False
    __set_relationships__ = False

    @classmethod
    def non_negative_float(
        cls,
        *,
        right_digits: int = 2,
        max_value: float | int = 100,
    ) -> float:
        """Generates a non-negative floating point number.

        Args:
            right_digits: The number of characters after the point.
            max_value: The maximum value of the generated number.

        Returns:
            A non-negative floating-point number with specified parameters.
        """
        return cls.__faker__.pyfloat(
            min_value=0,
            max_value=max_value,
            right_digits=right_digits,
        )

    @classmethod
    def fake(cls) -> Faker:
        """Return a faker instance to use."""
        return cls.__faker__


class BatteryFactory(BaseFactory[Battery]):
    """Factory for creating batteries.

    Attributes:
        name:
        voltage:
        residual_capacity:
        lifespan:
    """

    name = Use(BaseFactory.fake().company)
    voltage = Use(BaseFactory.non_negative_float)
    residual_capacity = Use(BaseFactory.non_negative_float)
    lifespan = Use(BaseFactory.non_negative_float)


class DeviceFactory(BaseFactory[Device]):
    """Factory for creating devices.

    Attributes:
        name:
        firmware_version:
    """

    name = Use(BaseFactory.fake().company)
    firmware_version = Use(
        BaseFactory.fake().pystr_format,
        string_format="#.##.###",
    )


class DeviceWithRelatedBatteriesFactory(DeviceFactory):
    """Factory for creating devices with related batteries.

    Attributes:
        batteries:
    """

    __set_foreign_keys__ = True
    __set_relationships__ = True

    batteries = Use(BatteryFactory.batch, size=MAX_BATTERIES_PER_DEVICE)
