"""Test IP → Geo enrichment with provider fallback chain."""
import pytest
from app.services import enrichment


@pytest.mark.asyncio
async def test_enrichment_uses_provider_a_by_default():
    """When all providers are up, Provider A is used."""
    enrichment.PROVIDER_A_DOWN = False
    enrichment.PROVIDER_B_DOWN = False

    result = await enrichment.enrich_ip("1.2.3.4")
    assert result["provider"] == "provider_a"
    assert result["country"] == "US"


@pytest.mark.asyncio
async def test_enrichment_falls_back_to_provider_b():
    """When Provider A is down, Provider B should be used."""
    enrichment.PROVIDER_A_DOWN = True
    enrichment.PROVIDER_B_DOWN = False

    result = await enrichment.enrich_ip("1.2.3.4")
    assert result["provider"] == "provider_b"

    # Cleanup
    enrichment.PROVIDER_A_DOWN = False


@pytest.mark.asyncio
async def test_enrichment_falls_back_to_provider_c():
    """When Providers A and B are down, Provider C should be used."""
    enrichment.PROVIDER_A_DOWN = True
    enrichment.PROVIDER_B_DOWN = True

    result = await enrichment.enrich_ip("1.2.3.4")
    assert result["provider"] == "provider_c"
    assert result["country"] == "Unknown"

    # Cleanup
    enrichment.PROVIDER_A_DOWN = False
    enrichment.PROVIDER_B_DOWN = False
