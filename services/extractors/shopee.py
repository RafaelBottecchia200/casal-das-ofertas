import re
from urllib.parse import urlparse

import requests

from services.extractors.base import BaseExtractor


class ShopeeExtractor(BaseExtractor):

    def __init__(self):
        self.session = requests.Session()

        self.session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 "
                    "(Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 "
                    "(KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                ),
                "Accept-Language": (
                    "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7"
                ),
            }
        )

    def can_handle(self, url: str) -> bool:

        dominio = urlparse(
            str(url or "")
        ).netloc.lower()

        return (
            dominio == "shopee.com.br"
            or dominio.endswith(".shopee.com.br")
        )

    def extract(self, url: str) -> str:

        print()
        print("🛍️ Marketplace identificado: Shopee")
        print("🔗 Resolvendo link da Shopee...")

        pagina_final = self._resolver_link(
            url
        )

        print("🌐 URL final:")
        print(pagina_final)

        shop_id, item_id = self._extrair_ids(
            pagina_final
        )

        print()
        print(f"🏪 Shop ID: {shop_id}")
        print(f"📦 Item ID: {item_id}")

        imagem = self._buscar_imagem(
            shop_id=shop_id,
            item_id=item_id,
        )

        if not imagem:
            raise RuntimeError(
                "Não foi possível localizar "
                "a imagem principal do produto da Shopee."
            )

        return imagem

    def _resolver_link(
        self,
        url: str,
    ) -> str:

        resposta = self.session.get(
            url,
            timeout=30,
            allow_redirects=True,
        )

        resposta.raise_for_status()

        return resposta.url

    def _extrair_ids(
        self,
        url: str,
    ) -> tuple[str, str]:

        # Formato:
        # /product/SHOP_ID/ITEM_ID
        padrao_product = re.search(
            r"/product/(\d+)/(\d+)",
            url,
        )

        if padrao_product:
            return (
                padrao_product.group(1),
                padrao_product.group(2),
            )

        # Alguns links usam:
        # /nome-da-loja/SHOP_ID/ITEM_ID
        caminho = urlparse(
            url
        ).path

        numeros = re.findall(
            r"\d+",
            caminho,
        )

        if len(numeros) >= 2:
            return (
                numeros[-2],
                numeros[-1],
            )

        raise RuntimeError(
            "Não foi possível extrair "
            "shop_id e item_id da URL da Shopee."
        )

    def _buscar_imagem(
        self,
        shop_id: str,
        item_id: str,
    ) -> str | None:

        endpoint = (
            "https://shopee.com.br/api/v4/item/get"
            f"?itemid={item_id}"
            f"&shopid={shop_id}"
        )

        print()
        print("📡 Consultando dados do produto...")

        resposta = self.session.get(
            endpoint,
            timeout=30,
            headers={
                "Referer": "https://shopee.com.br/",
                "Accept": "application/json",
            },
        )

        print(
            f"📡 Status HTTP: {resposta.status_code}"
        )

        if resposta.status_code != 200:
            return None

        try:
            dados = resposta.json()

        except ValueError:
            return None

        item = (
            dados.get("data")
            or dados.get("item")
            or {}
        )

        if not isinstance(
            item,
            dict,
        ):
            return None

        imagem = (
            item.get("image")
            or item.get("image_id")
        )

        if not imagem:
            imagens = item.get(
                "images",
                []
            )

            if imagens:
                imagem = imagens[0]

        if not imagem:
            return None

        imagem = str(
            imagem
        ).strip()

        if imagem.startswith(
            ("http://", "https://")
        ):
            return imagem

        return (
            "https://down-br.img.susercontent.com/"
            "file/"
            f"{imagem}"
        )