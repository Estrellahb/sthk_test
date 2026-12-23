"""主流程按名称取用领域插件。"""

from . import energy_dispatch, example
from .base import DomainPlugin


REGISTRY = {
    "energy_dispatch": DomainPlugin("energy_dispatch", energy_dispatch.synthesize, energy_dispatch.solve),
    "example": DomainPlugin("example", example.synthesize, example.solve),
}
