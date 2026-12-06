"""DESIGN PATTERN 2 - OBSERVER (the interface side).

Problem: when an order changes status, the player must be notified, but the Order class
should not know HOW (screen message, email, SMS...). Order only knows the OrderObserver interface;
NotificationService (notification app) implements it and is attached at start-up.
"""
from abc import ABC, abstractmethod


class OrderObserver(ABC):
    @abstractmethod
    def update(self, order) -> None:
        ...
