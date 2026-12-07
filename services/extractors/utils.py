import re
from urllib.parse import urlparse


def get_domain(url: str) -> str:
    return urlparse(url).netloc.lower().split(":")[0]


def is_amazon_domain(url: str) -> bool:
    dominio = get_domain(url)

    return (
        dominio == "amazon.com.br"
        or dominio.endswith(".amazon.com.br")
        or dominio == "amazon.com"
        or dominio.endswith(".amazon.com")
        or dominio == "amzn.to"
        or dominio.endswith(".amzn.to")
        or dominio == "a.co"
        or dominio.endswith(".a.co")
        or dominio == "link.amazon"
        or dominio.endswith(".link.amazon")
        or dominio == "media-amazon.com"
        or dominio.endswith(".media-amazon.com")
        or dominio == "images-amazon.com"
        or dominio.endswith(".images-amazon.com")
        or dominio == "ssl-images-amazon.com"
        or dominio.endswith(".ssl-images-amazon.com")
    )


def normalizar_imagem_amazon(url: str) -> str:
    if not url:
        return url

    if not any(
        dominio in url.lower()
        for dominio in (
            "images-amazon",
            "media-amazon",
            "ssl-images-amazon",
        )
    ):
        return url

    return re.sub(
        r"\._[^/]+_\.(jpg|jpeg|png|webp)(\?.*)?$",
        r".\1\2",
        url,
        flags=re.IGNORECASE,
    )