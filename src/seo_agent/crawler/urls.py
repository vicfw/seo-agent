from urllib.parse import urljoin, urlsplit, urlunsplit

DEFAULT_PORTS = {"http": 80, "https": 443}


def normalize_url(url: str, base: str | None = None) -> str | None:
    url = url.strip()
    if base:
        url = urljoin(base, url)

    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    if scheme not in DEFAULT_PORTS:
        return None

    host = (parts.hostname or "").lower()
    if not host:
        return None

    port = parts.port
    netloc = host if port in (None, DEFAULT_PORTS[scheme]) else f"{host}:{port}"

    path = parts.path.rstrip("/") or "/"

    return urlunsplit((scheme, netloc, path, parts.query, ""))


def is_same_domain(url: str, other_url: str) -> bool:
    host_a = (urlsplit(url).hostname or "").lower()
    host_b = (urlsplit(other_url).hostname or "").lower()
    return bool(host_a) and host_a == host_b


if __name__ == "__main__":
    base = "https://example.com/blog/post"
    examples = [
        "HTTPS://Example.COM/Blog/",
        "https://example.com:443/page#section",
        "https://example.com",
        "/about",
        "contact",
        "https://example.com/search?q=seo",
        "mailto:hi@example.com",
    ]
    for link in examples:
        print(f"{link!r:45} -> {normalize_url(link, base)}")