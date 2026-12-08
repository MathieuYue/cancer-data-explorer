"""World Bank indicators and country-year observations."""
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from pydantic import StringConstraints

from ..config import FIRST_DATA_YEAR
from ..db import query

router = APIRouter(prefix="/indicators", tags=["World Bank indicators"])


@router.get("")
def list_indicators():
    """List the stored World Bank indicator codes and names."""
    return query(
        """
        SELECT wb_code, indicator_name
        FROM Indicator
        ORDER BY indicator_name, wb_code
        """
    )


@router.get("/values")
def indicator_values(
    iso3: str = Query(..., pattern=r"^[A-Za-z]{3}$"),
    wb_code: str = Query(..., min_length=1, max_length=50),
    start_year: int = Query(..., ge=FIRST_DATA_YEAR, le=2023),
    end_year: int = Query(..., ge=FIRST_DATA_YEAR, le=2023),
):
    """Return annual values for one country's selected indicator."""
    if start_year > end_year:
        raise HTTPException(
            status_code=422,
            detail="start_year must be less than or equal to end_year",
        )

    return query(
        """
        SELECT ci.year, ci.value, i.unit
        FROM CountryIndicator AS ci
        JOIN Indicator AS i ON i.wb_code = ci.wb_code
        WHERE ci.iso3_code = %(iso3)s
          AND ci.wb_code = %(wb_code)s
          AND ci.year BETWEEN %(start_year)s AND %(end_year)s
        ORDER BY ci.year
        """,
        {
            "iso3": iso3.upper(),
            "wb_code": wb_code.upper(),
            "start_year": start_year,
            "end_year": end_year,
        },
    )



@router.get("/values-by-year")
def indicator_values_by_year(
    year: int = Query(..., ge=FIRST_DATA_YEAR, le=2023),
    wb_code: list[Annotated[str, StringConstraints(min_length=1, max_length=50)]] = Query(
        ..., min_length=1, max_length=3
    ),
):
    """Return values across countries for up to three indicators in one year."""
    return query(
        """
        SELECT ci.iso3_code, ci.wb_code, ci.value, i.unit
        FROM CountryIndicator AS ci
        JOIN Indicator AS i ON i.wb_code = ci.wb_code
        WHERE ci.year = %(year)s
          AND ci.wb_code = ANY(%(codes)s)
          AND ci.value IS NOT NULL
        ORDER BY ci.wb_code, ci.iso3_code
        """,
        {"year": year, "codes": [code.upper() for code in wb_code]},
    )
