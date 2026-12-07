from enum import StrEnum

from pydantic import BaseModel, Field


class BikeabilityIndicators(StrEnum):
    DETOUR_FACTORS = 'Detour Factors'
    NATURALNESS = 'Greenness'
    SLOPE = 'Slope'


class ComputeInputBikeability(BaseModel):
    optional_indicators: set[BikeabilityIndicators] = Field(
        title='Optional indicators',
        description='Computing these indicators for large areas may exceed '
        'the time limit for individual assessments in the Climate Action Navigator.',
        examples=[set()],
        default=set(),
    )
