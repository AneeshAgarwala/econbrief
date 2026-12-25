"""The structured draft that a model returns: separate claims with the figures they use."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class _Strict(BaseModel):
    # Structured output needs every field required and no others allowed.
    model_config = ConfigDict(extra="forbid")


class Figure(_Strict):
    """One fact a claim relies on, so that code can check it against the stored values."""

    kind: Literal["value", "change", "highest", "lowest"] = Field(
        description="value: a period's value. change: one period compared with an earlier one. "
        "highest or lowest: the highest or lowest value in the range shown."
    )
    shown: str = Field(
        description="The figure exactly as written in the text, with its unit, such as '4.8%' or "
        "'0.5 percentage points'. Empty only for a change whose size is not stated."
    )
    period: str = Field(
        description="The period's label, such as 'March 2025'. For a change, the later period."
    )
    compared_with: str = Field(description="For a change, the earlier period's label. Else empty.")


class Claim(_Strict):
    text: str = Field(description="One sentence.")
    figures: list[Figure]


class Draft(_Strict):
    claims: list[Claim]
