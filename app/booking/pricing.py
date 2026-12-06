"""DESIGN PATTERN 1 - STRATEGY.

Problem: the price of a court depends on WHEN it is rented (peak or off-peak hours).
Putting if/else in Court would make every new price rule a change inside Court.
Solution: each pricing rule is its own class behind the PricingStrategy interface,
and Court just uses the strategy it is given (class diagram: Court «use» PricingStrategy).
"""
from abc import ABC, abstractmethod
from datetime import time

PEAK_START = time(17, 0)
PEAK_END = time(22, 0)


class PricingStrategy(ABC):
    @abstractmethod
    def compute_price(self, court, slot) -> float:
        ...


class PeakPricing(PricingStrategy):
    MULTIPLIER = 1.25            # +25 % between 17:00 and 22:00

    def compute_price(self, court, slot) -> float:
        base = court.price_per_hour * slot.duration_minutes / 60
        return round(base * self.MULTIPLIER, 3)


class OffPeakPricing(PricingStrategy):
    MULTIPLIER = 0.85            # -15 % the rest of the day

    def compute_price(self, court, slot) -> float:
        base = court.price_per_hour * slot.duration_minutes / 60
        return round(base * self.MULTIPLIER, 3)


def strategy_for(slot) -> PricingStrategy:
    """Choose the strategy that matches the time slot."""
    if PEAK_START <= slot.start_time < PEAK_END:
        return PeakPricing()
    return OffPeakPricing()
