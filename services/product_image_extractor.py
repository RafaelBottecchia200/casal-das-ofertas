import html
import json
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from services.extractors.amazon import AmazonExtractor
from services.extractors.shein import SheinExtractor

class ProductImageExtractor:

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
                "Cache-Control": "no-cache",
                "Pragma": "no-cache",
            }
        )

    def obter_imagem(
        self,
        link_produto: str,
    ) -> str:
        """
        Recebe o link de uma página de produto e retorna
        a URL pública da imagem principal.
        """

        link_produto = str(
            link_produto or ""
        ).strip()

        if not link_produto:
            raise ValueError(
                "O link do produto não foi informado."
            )

        if not link_produto.startswith(
            ("http://", "https://")
        ):
            raise ValueError(
                "O link do produto não é uma URL válida."
            )

                # Caso o link já seja uma URL direta de imagem.
        if self._parece_url_de_imagem(link_produto):
            return link_produto

        # ==========================================================
        # AMAZON
        # ==========================================================

        amazon = AmazonExtractor()

        if amazon.can_handle(link_produto):
            print()
            print("🛒 Marketplace identificado: Amazon")
            print("🔎 Procurando imagem principal na Amazon...")

            imagem = amazon.extract(link_produto)

            print("✅ Imagem da Amazon encontrada:")
            print(imagem)

            return imagem

                # ==========================================================
        # SHEIN
        # ==========================================================

        shein = SheinExtractor()

        if shein.can_handle(link_produto):
            print()
            print("🛍️ Marketplace identificado: SHEIN")
            print("🔎 Procurando imagem principal na SHEIN...")

            imagem = shein.extract(link_produto)

            print("✅ Imagem da SHEIN encontrada:")
            print(imagem)

            return imagem

        # ==========================================================
        # EXTRAÇÃO ORIGINAL
        # Mercado Livre e demais marketplaces continuam aqui.
        # ==========================================================

        print()
        print("🔎 Procurando a imagem principal do produto...")
        print(f"🔗 Link informado: {link_produto}")

        try:
            resposta = self.session.get(
                link_produto,
                timeout=30,
                allow_redirects=True,
            )

            resposta.raise_for_status()

        except requests.Timeout as erro:
            raise RuntimeError(
                "A página do produto demorou demais para responder."
            ) from erro

        except requests.RequestException as erro:
            detalhe = ""

            if erro.response is not None:
                detalhe = (
                    f" Status HTTP: "
                    f"{erro.response.status_code}."
                )

            raise RuntimeError(
                "Não foi possível acessar a página do produto."
                f"{detalhe}"
            ) from erro

        pagina_final = resposta.url

        print(
            f"🌐 Página final após redirecionamentos: "
            f"{pagina_final}"
        )

        content_type = resposta.headers.get(
            "Content-Type",
            ""
        ).lower()

        if content_type.startswith("image/"):
            print(
                "✅ O link redirecionou diretamente "
                "para uma imagem."
            )

            return pagina_final

        soup = BeautifulSoup(
            resposta.text,
            "html.parser",
        )

        estrategias = [
            (
                "Open Graph",
                self._buscar_open_graph(
                    soup,
                    pagina_final,
                ),
            ),
            (
                "Twitter Card",
                self._buscar_twitter_image(
                    soup,
                    pagina_final,
                ),
            ),
            (
                "JSON-LD",
                self._buscar_json_ld(
                    soup,
                    pagina_final,
                ),
            ),
            (
                "itemprop=image",
                self._buscar_itemprop(
                    soup,
                    pagina_final,
                ),
            ),
            (
                "imagens da página",
                self._buscar_imagens_html(
                    soup,
                    pagina_final,
                ),
            ),
        ]

        for nome_estrategia, imagem_url in estrategias:
            imagem_url = self._limpar_url(
                imagem_url,
                pagina_final,
            )

            if not imagem_url:
                continue

            if self._imagem_indesejada(imagem_url):
                continue

            print(
                f"✅ Imagem encontrada usando "
                f"{nome_estrategia}:"
            )
            print(imagem_url)

            return imagem_url

        raise RuntimeError(
            "Não foi possível localizar automaticamente "
            "a imagem principal desse produto. "
            "A loja pode estar bloqueando acessos automáticos "
            "ou carregando a imagem somente com JavaScript."
        )

    def _buscar_open_graph(
        self,
        soup: BeautifulSoup,
        pagina_url: str,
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

            if tag:
                imagem = tag.get("content")

                if imagem:
                    return urljoin(
                        pagina_url,
                        imagem,
                    )

        return None

    def _buscar_twitter_image(
        self,
        soup: BeautifulSoup,
        pagina_url: str,
    ) -> str | None:
        propriedades = [
            "twitter:image",
            "twitter:image:src",
        ]

        for propriedade in propriedades:
            tag = soup.find(
                "meta",
                attrs={
                    "name": propriedade,
                },
            )

            if not tag:
                tag = soup.find(
                    "meta",
                    attrs={
                        "property": propriedade,
                    },
                )

            if tag:
                imagem = tag.get("content")

                if imagem:
                    return urljoin(
                        pagina_url,
                        imagem,
                    )

        return None

    def _buscar_json_ld(
        self,
        soup: BeautifulSoup,
        pagina_url: str,
    ) -> str | None:
        scripts = soup.find_all(
            "script",
            attrs={
                "type": "application/ld+json",
            },
        )

        for script in scripts:
            conteudo = script.string

            if not conteudo:
                conteudo = script.get_text(
                    strip=True
                )

            if not conteudo:
                continue

            try:
                dados = json.loads(conteudo)

            except json.JSONDecodeError:
                continue

            imagem = self._encontrar_imagem_json(
                dados
            )

            if imagem:
                return urljoin(
                    pagina_url,
                    imagem,
                )

        return None

    def _encontrar_imagem_json(
        self,
        dados: Any,
    ) -> str | None:
        if isinstance(dados, list):
            for item in dados:
                imagem = self._encontrar_imagem_json(
                    item
                )

                if imagem:
                    return imagem

            return None

        if not isinstance(dados, dict):
            return None

        tipo = dados.get("@type", "")

        if isinstance(tipo, list):
            tipos = [
                str(item).lower()
                for item in tipo
            ]
        else:
            tipos = [
                str(tipo).lower()
            ]

        eh_produto = any(
            tipo_item in {
                "product",
                "individualproduct",
                "productgroup",
                "offer",
            }
            for tipo_item in tipos
        )

        if eh_produto and "image" in dados:
            imagem = self._converter_campo_imagem(
                dados.get("image")
            )

            if imagem:
                return imagem

        grafo = dados.get("@graph")

        if grafo:
            imagem = self._encontrar_imagem_json(
                grafo
            )

            if imagem:
                return imagem

        for chave, valor in dados.items():
            if chave.lower() == "image":
                imagem = self._converter_campo_imagem(
                    valor
                )

                if imagem:
                    return imagem

        for valor in dados.values():
            if isinstance(valor, (dict, list)):
                imagem = self._encontrar_imagem_json(
                    valor
                )

                if imagem:
                    return imagem

        return None

    def _converter_campo_imagem(
        self,
        valor: Any,
    ) -> str | None:
        if isinstance(valor, str):
            return valor

        if isinstance(valor, list):
            for item in valor:
                imagem = self._converter_campo_imagem(
                    item
                )

                if imagem:
                    return imagem

            return None

        if isinstance(valor, dict):
            propriedades = [
                "url",
                "contentUrl",
                "thumbnailUrl",
            ]

            for propriedade in propriedades:
                imagem = valor.get(propriedade)

                if isinstance(imagem, str):
                    return imagem

        return None

    def _buscar_itemprop(
        self,
        soup: BeautifulSoup,
        pagina_url: str,
    ) -> str | None:
        tag = soup.find(
            attrs={
                "itemprop": "image",
            }
        )

        if not tag:
            return None

        imagem = (
            tag.get("content")
            or tag.get("src")
            or tag.get("data-src")
            or tag.get("href")
        )

        if imagem:
            return urljoin(
                pagina_url,
                imagem,
            )

        return None

    def _buscar_imagens_html(
        self,
        soup: BeautifulSoup,
        pagina_url: str,
    ) -> str | None:
        candidatas = []

        for tag in soup.find_all("img"):
            imagem = (
                tag.get("data-zoom")
                or tag.get("data-zoom-image")
                or tag.get("data-large")
                or tag.get("data-src")
                or tag.get("data-original")
                or tag.get("src")
            )

            if not imagem:
                srcset = tag.get("srcset")

                if srcset:
                    imagem = self._maior_imagem_srcset(
                        srcset
                    )

            if not imagem:
                continue

            imagem = self._limpar_url(
                imagem,
                pagina_url,
            )

            if not imagem:
                continue

            if self._imagem_indesejada(imagem):
                continue

            largura = self._converter_inteiro(
                tag.get("width")
            )

            altura = self._converter_inteiro(
                tag.get("height")
            )

            pontuacao = largura * altura

            texto_alternativo = str(
                tag.get("alt", "")
            ).lower()

            classes = " ".join(
                tag.get("class", [])
            ).lower()

            identificador = str(
                tag.get("id", "")
            ).lower()

            contexto = (
                texto_alternativo
                + " "
                + classes
                + " "
                + identificador
            )

            palavras_produto = [
                "product",
                "produto",
                "gallery",
                "galeria",
                "main",
                "principal",
                "zoom",
            ]

            if any(
                palavra in contexto
                for palavra in palavras_produto
            ):
                pontuacao += 1_000_000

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

    def _maior_imagem_srcset(
        self,
        srcset: str,
    ) -> str | None:
        candidatas = []

        for item in srcset.split(","):
            partes = item.strip().split()

            if not partes:
                continue

            url = partes[0]
            tamanho = 0

            if len(partes) > 1:
                descricao = partes[1].lower()

                try:
                    if descricao.endswith("w"):
                        tamanho = int(
                            descricao[:-1]
                        )

                    elif descricao.endswith("x"):
                        tamanho = int(
                            float(
                                descricao[:-1]
                            ) * 1000
                        )

                except ValueError:
                    tamanho = 0

            candidatas.append(
                (
                    tamanho,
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

    def _limpar_url(
        self,
        imagem_url: str | None,
        pagina_url: str,
    ) -> str | None:
        if not imagem_url:
            return None

        imagem_url = html.unescape(
            str(imagem_url)
        ).strip()

        imagem_url = imagem_url.strip(
            "\"'"
        )

        if not imagem_url:
            return None

        if imagem_url.startswith("data:"):
            return None

        if imagem_url.startswith("//"):
            return "https:" + imagem_url

        return urljoin(
            pagina_url,
            imagem_url,
        )

    def _imagem_indesejada(
        self,
        imagem_url: str,
    ) -> bool:
        url_minuscula = imagem_url.lower()

        termos_indesejados = [
            "logo",
            "favicon",
            "sprite",
            "icon",
            "placeholder",
            "loading",
            "tracking",
            "pixel",
            "badge",
            "banner-cookie",
            "avatar",
        ]

        if any(
            termo in url_minuscula
            for termo in termos_indesejados
        ):
            return True

        if url_minuscula.endswith(".svg"):
            return True

        return False

    def _parece_url_de_imagem(
        self,
        url: str,
    ) -> bool:
        caminho = urlparse(
            url
        ).path.lower()

        extensoes = (
            ".jpg",
            ".jpeg",
            ".png",
            ".webp",
            ".gif",
            ".avif",
        )

        return caminho.endswith(
            extensoes
        )

    def _converter_inteiro(
        self,
        valor: Any,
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

        except (TypeError, ValueError):
            return 0