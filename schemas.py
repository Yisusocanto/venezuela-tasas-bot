from datetime import date
from enum import Enum

from pydantic import BaseModel


class Currency(BaseModel):
    code: str
    name: str


class CurrencyRate(BaseModel):
    exchangeRate: float
    creationDate: date
    currency: Currency


class RatesResponse(BaseModel):
    dolar: CurrencyRate
    euro: CurrencyRate
    lira: CurrencyRate
    rublo: CurrencyRate


class CurrencyOptions(str, Enum):
    all = "all"
    dolar = "dolar"
    euro = "euro"
    lira = "lira"
    rublo = "rublo"
