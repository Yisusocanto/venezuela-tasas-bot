import os

import httpx
from dotenv import load_dotenv

from schemas import CurrencyOptions, CurrencyRate, RatesResponse

load_dotenv()

API_URL = os.getenv("API_URL", "")


async def get_rates() -> RatesResponse | None:
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{API_URL}/rates/")
        if response.is_error:
            return None

    return RatesResponse(**response.json())


async def get_currency_rate(
    currency: CurrencyOptions,
) -> CurrencyRate | None:
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{API_URL}/rates/{currency}")
        if response.is_error:
            return None

        return CurrencyRate(**response.json()["rate"])
