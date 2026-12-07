import json

import requests
from bs4 import BeautifulSoup

from services.extractors.base import BaseExtractor


class SheinExtractor(BaseExtractor):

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
                "Accept": (
                    "text/html,application/xhtml+xml,"
                    "application/xml;q=0.9,image/avif,"
                    "image/webp,image/apng,*/*;q=0.8"
                ),
                "Accept-Language": (
                    "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7"
                ),
            }
        )

    def can_handle(self, url: str) -> bool:
        url = str(url or "").lower()

        return (
            "shein.com" in url
            or "shein.com.br" in url
            or "onelink.shein.com" in url
        )

    def extract(self, url: str) -> str:

        print()
        print("🛍️ Marketplace identificado: SHEIN")
        print("🔗 Resolvendo link da SHEIN...")

        resposta = self.session.get(
            url,
            timeout=30,
            allow_redirects=True,
        )

        resposta.raise_for_status()

        pagina_final = resposta.url

        print("🌐 Página final:")
        print(pagina_final)

        soup = BeautifulSoup(
            resposta.text,
            "html.parser",
        )

        imagem = self._buscar_open_graph(
            soup
        )

        if imagem:
            print()
            print("✅ Imagem encontrada via Open Graph:")
            print(imagem)

            return imagem

        imagem = self._buscar_json_ld(
            soup
        )

        if imagem:
            print()
            print("✅ Imagem encontrada via JSON-LD:")
            print(imagem)

            return imagem

        imagem = self._buscar_imagem_html(
            soup
        )

        if imagem:
            print()
            print("✅ Imagem encontrada no HTML:")
            print(imagem)

            return imagem

        raise RuntimeError(
            "Não foi possível localizar a imagem principal "
            "do produto da SHEIN."
        )

    def _buscar_open_graph(
        self,
        soup: BeautifulSoup,
    ) -> str | None:

        propriedades = [
            "og:image:secure_url",
            "og:image:url",
            "og:image",
        ]

        for propriedade in propriedades:

            tag = soup.find(
                "meta",
                attrs={
                    "property": propriedade,
                },
            )

            if not tag:
                continue

            imagem = tag.get(
                "content"
            )

            if imagem:
                return imagem

        return None

    def _buscar_json_ld(
        self,
        soup: BeautifulSoup,
    ) -> str | None:

        scripts = soup.find_all(
            "script",
            attrs={
                "type": "application/ld+json",
            },
        )

        for script in scripts:

            conteudo = (
                script.string
                or script.get_text(strip=True)
            )

            if not conteudo:
                continue

            try:
                dados = json.loads(
                    conteudo
                )

            except json.JSONDecodeError:
                continue

            imagem = self._encontrar_imagem_json(
                dados
            )

            if imagem:
                return imagem

        return None

    def _encontrar_imagem_json(
        self,
        dados,
    ) -> str | None:

        if isinstance(
            dados,
            list,
        ):

            for item in dados:

                imagem = self._encontrar_imagem_json(
                    item
                )

                if imagem:
                    return imagem

            return None

        if not isinstance(
            dados,
            dict,
        ):
            return None

        if "image" in dados:

            imagem = dados.get(
                "image"
            )

            if isinstance(
                imagem,
                str,
            ):
                return imagem

            if isinstance(
                imagem,
                list,
            ) and imagem:

                primeiro = imagem[0]

                if isinstance(
                    primeiro,
                    str,
                ):
                    return primeiro

                if isinstance(
                    primeiro,
                    dict,
                ):
                    return (
                        primeiro.get("url")
                        or primeiro.get("contentUrl")
                    )

            if isinstance(
                imagem,
                dict,
            ):

                return (
                    imagem.get("url")
                    or imagem.get("contentUrl")
                )

        for valor in dados.values():

            if isinstance(
                valor,
                (dict, list),
            ):

                imagem = self._encontrar_imagem_json(
                    valor
                )

                if imagem:
                    return imagem

        return None

    def _buscar_imagem_html(
        self,
        soup: BeautifulSoup,
    ) -> str | None:

        candidatas = []

        for tag in soup.find_all(
            "img"
        ):

            imagem = (
                tag.get("data-src")
                or tag.get("data-original")
                or tag.get("src")
            )

            if not imagem:
                continue

            imagem = str(
                imagem
            ).strip()

            if not imagem.startswith(
                ("http://", "https://", "//")
            ):
                continue

            if imagem.startswith("//"):
                imagem = (
                    "https:"
                    + imagem
                )

            if self._imagem_indesejada(
                imagem
            ):
                continue

            largura = self._converter_inteiro(
                tag.get("width")
            )

            altura = self._converter_inteiro(
                tag.get("height")
            )

            pontuacao = (
                largura
                * altura
            )

            contexto = (
                str(
                    tag.get(
                        "alt",
                        "",
                    )
                )
                + " "
                + " ".join(
                    tag.get(
                        "class",
                        [],
                    )
                )
            ).lower()

            if any(
                palavra in contexto
                for palavra in (
                    "product",
                    "goods",
                    "main",
                    "gallery",
                    "zoom",
                )
            ):
                pontuacao += (
                    1_000_000
                )

            candidatas.append(
                (
                    pontuacao,
                    imagem,
                )
            )

        if not candidatas:
            return None

        candidatas.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        return candidatas[0][1]

    def _imagem_indesejada(
        self,
        url: str,
    ) -> bool:

        url = str(
            url or ""
        ).lower()

        termos = [
            "logo",
            "favicon",
            "icon",
            "sprite",
            "placeholder",
            "loading",
            "avatar",
            "tracking",
            "pixel",
            "banner",
            "captcha",
        ]

        if any(
            termo in url
            for termo in termos
        ):
            return True

        if url.endswith(
            (
                ".svg",
                ".ico",
            )
        ):
            return True

        return False

    def _converter_inteiro(
        self,
        valor,
    ) -> int:

        try:
            texto = str(
                valor or "0"
            )

            texto = "".join(
                caractere
                for caractere in texto
                if caractere.isdigit()
            )

            return int(
                texto or 0
            )

        except (
            TypeError,
            ValueError,
        ):
            return 0