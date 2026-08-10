"""Stable provider contract used by generation services."""

from abc import ABC, abstractmethod


class ProviderNotConfigured(ValueError):
    pass


class AIProvider(ABC):
    name = "base"

    @abstractmethod
    def test_connection(self):
        """Return a connection/configuration status dictionary."""

    @abstractmethod
    def analyze_product(self, product):
        """Analyze product images and return structured metadata."""

    @abstractmethod
    def generate_image(self, product, prompt, count=1, model_profile=None, ratio="3:4", quality="hd", mode="standard"):
        """Generate images and return (urls, model_name)."""

    @abstractmethod
    def estimate_cost(self, count=1, quality="hd", mode="standard"):
        """Return an estimated provider cost description."""
