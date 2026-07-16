import logging

logger = logging.getLogger("side_effects")

# Toggle for testing: set to True to simulate the side effect failing
SIDE_EFFECT_SHOULD_FAIL = False


async def send_confirmation_email(email: str, widget_name: str) -> None:
    """
    Mock: Send a confirmation email to the submitter.
    In production, this would call SendGrid/SES/Mailgun.
    """
    if SIDE_EFFECT_SHOULD_FAIL:
        raise ConnectionError("Email service is down (simulated)")

    logger.info(f"[MOCK EMAIL] Confirmation sent to {email} for widget '{widget_name}'")


async def fire_webhook(webhook_url: str, payload: dict) -> None:
    """
    Mock: Fire a webhook notification to the widget owner.
    In production, this would use httpx to POST to the webhook URL.
    """
    if SIDE_EFFECT_SHOULD_FAIL:
        raise ConnectionError("Webhook delivery failed (simulated)")

    logger.info(f"[MOCK WEBHOOK] Fired to {webhook_url} with payload keys: {list(payload.keys())}")


async def run_side_effects(submission_data: dict, widget_name: str) -> None:
    """
    Fire-and-forget side effects after a successful submission.

    CRITICAL: If any side effect fails, we log the error but
    DO NOT re-raise — the submission is already stored and must
    return 201 to the caller.
    """
    # Try to send confirmation email if an email was submitted
    email = submission_data.get("email")
    if email:
        try:
            await send_confirmation_email(email, widget_name)
        except Exception as e:
            logger.error(f"Side effect FAILED (email to {email}): {e}")

    # Try to fire webhook
    try:
        await fire_webhook(
            "https://example.com/webhook",
            {"widget": widget_name, "data": submission_data},
        )
    except Exception as e:
        logger.error(f"Side effect FAILED (webhook): {e}")
