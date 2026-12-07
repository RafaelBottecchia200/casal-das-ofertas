import html
import json

import requests
from bs4 import BeautifulSoup

from services.extractors.base import BaseExtractor
from services.extractors.utils import (
    is_amazon_domain,
    normalizar_imagem_amazon,
)


class AmazonExtractor(BaseExtractor):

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
        return is_amazon_domain(url)

    def extract(self, url: str) -> str:
        response = self.session.get(
            url,
            timeout=30,
            allow_redirects=True,
        )

        response.raise_for_status()

        pagina_final = response.url

        if not is_amazon_domain(pagina_final):
            raise RuntimeError(
                "O link não redirecionou para uma página da Amazon."
            )

        soup = BeautifulSoup(
            response.text,
            "html.parser",
        )

        imagem = self._buscar_imagem_principal(
            soup
        )

        if not imagem:
            raise RuntimeError(
                "Não foi possível localizar a imagem principal da Amazon."
            )

        return normalizar_imagem_amazon(
            imagem
        )

    def _buscar_imagem_principal(
        self,
        soup: BeautifulSoup,
    ) -> str | None:

        seletores = [
            "#landingImage",
            "#imgBlkFront",
            "#main-image",
            "img[data-old-hires]",
            "#imageBlock img",
            "#imageBlock_feature_div img",
        ]

        for seletor in seletores:
            tag = soup.select_one(
                seletor
            )

            if not tag:
                continue

            imagem_grande = tag.get(
                "data-old-hires"
            )

            if imagem_grande:
                return imagem_grande

            dynamic_image = tag.get(
                "data-a-dynamic-image"
            )

            if dynamic_image:
                imagem = self._extrair_dynamic_image(
                    dynamic_image
                )

                if imagem:
                    return imagem

            src = tag.get("src")

            if src:
                return src

        return None

    def _extrair_dynamic_image(
        self,
        valor: str,
    ) -> str | None:

        try:
            dados = json.loads(
                html.unescape(valor)
            )

        except (
            json.JSONDecodeError,
            TypeError,
        ):
            return None

        if not isinstance(
            dados,
            dict,
        ):
            return None

        candidatas = []

        for url, dimensoes in dados.items():
            area = 0

            if (
                isinstance(dimensoes, list)
                and len(dimensoes) >= 2
            ):
                try:
                    largura = int(
                        dimensoes[0]
                    )

                    altura = int(
                        dimensoes[1]
                    )

                    area = largura * altura

                except (
                    TypeError,
                    ValueError,
                ):
                    area = 0

            candidatas.append(
                (
                    area,
                    url,
                )
            )

        if not candidatas:
            return None

        candidatas.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        return candidatas[0][1]