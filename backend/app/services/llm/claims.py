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


# For a brief with several series, each figure also names its series.


class SeriesFigure(_Strict):
    series: str = Field(description="The series' name, exactly as given.")
    kind: Literal["value", "change", "highest", "lowest", "difference"] = Field(
        description="As for one series. difference: this series compared with another one for "
        "the same period."
    )
    shown: str = Field(
        description="The figure exactly as written in the text, with its unit. Empty only for a "
        "change or difference whose size is not stated."
    )
    period: str = Field(description="The period's label. For a change, the later period.")
    compared_with: str = Field(
        description="For a change, the earlier period's label. For a difference, the other "
        "series' name. Else empty."
    )


class SeriesClaim(_Strict):
    text: str = Field(description="One sentence.")
    figures: list[SeriesFigure]


class SeriesDraft(_Strict):
    claims: list[SeriesClaim]


# A possible reading (Spec.md LENS-4), in the six parts set by docs/Economic_schools.md §1.

Strength = Literal["Consistent", "Partly consistent", "No clear reading"]


class Reading(_Strict):
    observation: str = Field(description="What the supplied figures show, with no theory.")
    interpretation: str = Field(description="How they might be read, hedged and attributed.")
    tenets: list[str] = Field(description="The IDs of the tenets relied on, such as 'ABC-1'.")
    limitations: str = Field(description="What is missing, and what cannot be tested.")
    would_weaken: str = Field(description="Evidence that would count against this reading.")
    strength: Strength
    strength_reason: str = Field(description="One or two sentences on why.")
