import logging

logger = logging.getLogger("enrichment")

# ── Toggle for testing: set to True to simulate Provider A being down ──
PROVIDER_A_DOWN = False
PROVIDER_B_DOWN = False


async def provider_a(ip: str) -> dict | None:
    """
    Mock geo provider A — the primary provider.
    Returns geo data based on IP. Can be toggled "down" for testing.
    """
    if PROVIDER_A_DOWN:
        raise ConnectionError("Provider A is down (simulated)")

    # Mock: return deterministic geo based on IP
    return {
        "country": "US",
        "city": "San Francisco",
        "provider": "provider_a",
    }


async def provider_b(ip: str) -> dict | None:
    """
    Mock geo provider B — the secondary fallback.
    Can be toggled "down" for testing.
    """
    if PROVIDER_B_DOWN:
        raise ConnectionError("Provider B is down (simulated)")

    return {
        "country": "US",
        "city": "New York",
        "provider": "provider_b",
    }


async def provider_c(ip: str) -> dict | None:
    """
    Mock geo provider C — the last resort. Always returns a default.
    """
    return {
        "country": "Unknown",
        "city": "Unknown",
        "provider": "provider_c",
    }


async def enrich_ip(ip: str) -> dict:
    """
    IP → Geo enrichment using a 3-provider fallback chain.
    Tries Provider A → Provider B → Provider C → graceful degradation (null geo).

    This mirrors FlyRank's real 3-provider chain in popover-submissions.
    """
    providers = [
        ("provider_a", provider_a),
        ("provider_b", provider_b),
        ("provider_c", provider_c),
    ]

    for name, provider_fn in providers:
        try:
            result = await provider_fn(ip)
            if result:
                logger.info(f"Enrichment succeeded via {name} for IP {ip}")
                return result
        except Exception as e:
            logger.warning(f"Enrichment provider {name} failed for IP {ip}: {e}")
            continue

    # All providers failed — degrade gracefully
    logger.error(f"All enrichment providers failed for IP {ip}")
    return {
        "country": None,
        "city": None,
        "provider": None,
    }
