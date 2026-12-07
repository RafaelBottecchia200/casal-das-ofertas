import os
from urllib.parse import urlparse

import requests


class ImageDownloader:

    def __init__(self):
        self.pasta = "temp"

        os.makedirs(
            self.pasta,
            exist_ok=True
        )

    def baixar(self, url, id_promocao):
        if not url:
            raise ValueError(
                "A URL da imagem não foi informada."
            )

        headers = {
            "User-Agent": (
                "Mozilla/5.0 "
                "(Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 "
                "(KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }

        resposta = requests.get(
            url,
            headers=headers,
            timeout=30
        )

        resposta.raise_for_status()

        extensao = self._descobrir_extensao(
            url=url,
            content_type=resposta.headers.get(
                "Content-Type",
                ""
            )
        )

        caminho = os.path.join(
            self.pasta,
            f"promocao_{id_promocao}{extensao}"
        )

        with open(caminho, "wb") as arquivo:
            arquivo.write(resposta.content)

        print(
            f"🖼️ Imagem baixada com sucesso: {caminho}"
        )

        return caminho

    def _descobrir_extensao(
        self,
        url,
        content_type
    ):
        content_type = content_type.lower()

        extensoes_por_tipo = {
            "image/jpeg": ".jpg",
            "image/jpg": ".jpg",
            "image/png": ".png",
            "image/webp": ".webp",
            "image/gif": ".gif"
        }

        for tipo, extensao in extensoes_por_tipo.items():
            if tipo in content_type:
                return extensao

        caminho_url = urlparse(url).path.lower()

        extensoes_permitidas = (
            ".jpg",
            ".jpeg",
            ".png",
            ".webp",
            ".gif"
        )

        for extensao in extensoes_permitidas:
            if caminho_url.endswith(extensao):
                if extensao == ".jpeg":
                    return ".jpg"

                return extensao

        return ".jpg"

    def apagar(self, caminho):
        if caminho and os.path.exists(caminho):
            os.remove(caminho)

            print(
                f"🧹 Imagem temporária removida: {caminho}"
            )