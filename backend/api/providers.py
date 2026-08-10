"""Provider registry; new providers register here without changing generation logic."""

from ..providers import AliyunProvider, NanoBananaProvider, SeedreamProvider, TencentProvider


class ProviderRegistry:
    def __init__(self, providers=None, default="seedream"):
        items = providers or (AliyunProvider(), SeedreamProvider(), TencentProvider(), NanoBananaProvider())
        self._providers = {provider.name: provider for provider in items}
        self.default = default

    def get(self, name=None):
        key = name or self.default
        if key not in self._providers:
            raise ValueError(f"未知 AI Provider：{key}")
        return self._providers[key]

    def select(self, mode="standard", workflow="tryon", requested=None):
        # V2.3.8 single-provider mode: all image generation stays on
        # Volcengine; model fallback happens only inside SeedreamProvider.
        return self.get("seedream")

    def statuses(self):
        return {name: provider.test_connection() for name, provider in self._providers.items()}
