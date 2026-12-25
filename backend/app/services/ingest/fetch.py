"""HTTP fetching with timeouts and retries."""

import logging
import time

import httpx

log = logging.getLogger(__name__)

USER_AGENT = "EconBrief/0.1 (research data tool)"
RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})


class FetchError(RuntimeError):
    """Raised when a source cannot be fetched."""


def make_client(transport: httpx.BaseTransport | None = None) -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": USER_AGENT},
        timeout=httpx.Timeout(120.0, connect=15.0),
        follow_redirects=True,
        transport=transport,
    )


def fetch_text(
    client: httpx.Client, url: str, *, attempts: int = 3, backoff_seconds: float = 2.0
) -> str:
    """GET `url` and return its body. Network errors and 429/5xx responses are retried."""
    last_problem = ""
    for attempt in range(1, attempts + 1):
        try:
            response = client.get(url)
        except httpx.HTTPError as e:
            last_problem = f"{type(e).__name__}: {e}"
        else:
            if response.status_code == 200:
                try:
                    return response.content.decode("utf-8-sig")
                except UnicodeDecodeError as e:
                    raise FetchError(f"{url} is not UTF-8 text: {e}") from e
            if response.status_code not in RETRYABLE_STATUS:
                raise FetchError(f"HTTP {response.status_code} from {url}")
            last_problem = f"HTTP {response.status_code}"
        log.warning("fetch attempt %d/%d failed for %s: %s", attempt, attempts, url, last_problem)
        if attempt < attempts:
            time.sleep(backoff_seconds * attempt)
    raise FetchError(f"Failed to fetch {url} after {attempts} attempts ({last_problem})")
