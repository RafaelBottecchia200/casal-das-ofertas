from playwright.sync_api import sync_playwright

from services.extractors.base import BaseExtractor


class MagaluExtractor(BaseExtractor):

    def __init__(self):
        self.user_agent = (
            "Mozilla/5.0 "
            "(Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 "
            "(KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        )

    def can_handle(self, url: str) -> bool:
        url = str(url or "").lower()

        return any(
            dominio in url
            for dominio in (
                "magazineluiza.com.br",
                "magalu.com",
                "magazineluiza.onelink.me",
                "onelink.me",
            )
        )

    def extract(self, url: str) -> str:

        print()
        print("🛍️ Marketplace identificado: Magalu")
        print("🌐 Abrindo página com Chromium...")

        with sync_playwright() as playwright:

            browser = playwright.chromium.launch(
                headless=True
            )

            context = browser.new_context(
                user_agent=self.user_agent,
                locale="pt-BR",
                viewport={
                    "width": 1366,
                    "height": 900,
                },
            )

            page = context.new_page()

            try:
                page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=60000,
                )

                page.wait_for_timeout(5000)

                pagina_final = page.url

                print(
                    f"🌐 Página final: {pagina_final}"
                )

                if (
                    "magazineluiza.com.br"
                    not in pagina_final.lower()
                ):
                    raise RuntimeError(
                        "O link não redirecionou para "
                        "uma página válida do Magalu."
                    )

                imagem = self._buscar_imagem_principal(
                    page
                )

                if not imagem:
                    raise RuntimeError(
                        "Não foi possível localizar "
                        "a imagem principal do produto no Magalu."
                    )

                print(
                    "✅ Imagem principal encontrada:"
                )
                print(imagem)

                return imagem

            finally:
                context.close()
                browser.close()

    def _buscar_imagem_principal(
        self,
        page,
    ) -> str | None:

        # =====================================================
        # 1. PRIMEIRO:
        # tenta imagens reais do CDN de produtos do Magalu
        # =====================================================

        try:
            imagens = page.locator(
                "img"
            ).evaluate_all(
                """
                elementos => elementos.map(elemento => ({
                    src:
                        elemento.currentSrc ||
                        elemento.src ||
                        elemento.getAttribute('data-src') ||
                        '',
                    width:
                        elemento.naturalWidth ||
                        elemento.width ||
                        0,
                    height:
                        elemento.naturalHeight ||
                        elemento.height ||
                        0,
                    alt:
                        elemento.alt || ''
                }))
                """
            )

            candidatas = []

            for imagem in imagens:

                url = str(
                    imagem.get("src", "")
                ).strip()

                if not url:
                    continue

                if self._imagem_indesejada(
                    url
                ):
                    continue

                largura = self._converter_inteiro(
                    imagem.get("width")
                )

                altura = self._converter_inteiro(
                    imagem.get("height")
                )

                area = largura * altura

                pontuacao = area

                url_lower = url.lower()

                # CDN principal de imagens de produtos do Magalu.
                if "a-static.mlcdn.com.br" in url_lower:
                    pontuacao += 10_000_000

                elif "mlcdn.com.br" in url_lower:
                    pontuacao += 5_000_000

                alt = str(
                    imagem.get("alt", "")
                ).lower()

                if alt:
                    pontuacao += 1_000_000

                if largura >= 300 and altura >= 300:
                    pontuacao += 2_000_000

                candidatas.append(
                    (
                        pontuacao,
                        url,
                    )
                )

            if candidatas:

                candidatas.sort(
                    key=lambda item: item[0],
                    reverse=True,
                )

                melhor_imagem = candidatas[0][1]

                if melhor_imagem:
                    return melhor_imagem

        except Exception:
            pass

        # =====================================================
        # 2. FALLBACK:
        # metadados Open Graph / Twitter
        # =====================================================

        imagem = self._buscar_og_image(
            page
        )

        if imagem and not self._imagem_indesejada(
            imagem
        ):
            return imagem

        return None

    def _buscar_og_image(
        self,
        page,
    ) -> str | None:

        seletores = [
            'meta[property="og:image:secure_url"]',
            'meta[property="og:image:url"]',
            'meta[property="og:image"]',
            'meta[name="twitter:image"]',
            'meta[property="twitter:image"]',
        ]

        for seletor in seletores:

            try:
                locator = page.locator(
                    seletor
                ).first

                if locator.count() == 0:
                    continue

                imagem = locator.get_attribute(
                    "content"
                )

                if (
                    imagem
                    and not self._imagem_indesejada(
                        imagem
                    )
                ):
                    return imagem

            except Exception:
                continue

        return None

    def _imagem_indesejada(
        self,
        url: str,
    ) -> bool:

        url = str(
            url or ""
        ).lower()

        if not url:
            return True

        termos = [
            "logo",
            "favicon",
            "icon",
            "sprite",
            "placeholder",
            "loading",
            "banner",
            "tracking",
            "pixel",
            "avatar",
            "captcha",
            "error-robot",
            "/shared/magalu/",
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
            return int(
                valor or 0
            )

        except (
            TypeError,
            ValueError,
        ):
            return 0