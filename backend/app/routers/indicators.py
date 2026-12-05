"""World Bank indicators and country-year observations."""
from fastapi import APIRouter, HTTPException, Query

from ..config import FIRST_DATA_YEAR
from ..db import query

router = APIRouter(prefix="/indicators", tags=["World Bank indicators"])


@router.get("")
def list_indicators():
    """List the World Bank indicator codes and metadata stored in the app."""
    return query(
        """
        SELECT wb_code, indicator_name, unit, category
        FROM Indicator
        ORDER BY indicator_name, wb_code
        """
    )


@router.get("/values")
def indicator_values(
    iso3: str | None = Query(None, pattern=r"^[A-Za-z]{3}$"),
    wb_code: str | None = Query(None, min_length=1, max_length=50),
    start_year: int = Query(FIRST_DATA_YEAR, ge=FIRST_DATA_YEAR, le=9999),
    end_year: int | None = Query(None, ge=FIRST_DATA_YEAR, le=9999),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    """Return stored indicator observations with optional filters and pagination."""
    if end_year is not None and start_year > end_year:
        raise HTTPException(
            status_code=422,
            detail="start_year must be less than or equal to end_year",
        )

    return query(
        """
        SELECT ci.iso3_code, c.country_name,
               ci.wb_code, i.indicator_name, i.unit, i.category,
               ci.year, ci.value
        FROM CountryIndicator AS ci
        JOIN Country AS c ON c.iso3_code = ci.iso3_code
        JOIN Indicator AS i ON i.wb_code = ci.wb_code
        WHERE (%(iso3)s::text IS NULL OR ci.iso3_code = %(iso3)s)
          AND (%(wb_code)s::text IS NULL OR ci.wb_code = %(wb_code)s)
          AND ci.year >= %(start_year)s
          AND (%(end_year)s::int IS NULL OR ci.year <= %(end_year)s)
        ORDER BY ci.iso3_code, ci.wb_code, ci.year
        LIMIT %(limit)s OFFSET %(offset)s
        """,
        {
            "iso3": iso3.upper() if iso3 is not None else None,
            "wb_code": wb_code.upper() if wb_code is not None else None,
            "start_year": start_year,
            "end_year": end_year,
            "limit": limit,
            "offset": offset,
        },
    )
