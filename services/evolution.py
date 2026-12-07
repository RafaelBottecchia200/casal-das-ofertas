import base64
import io
import os
from typing import Optional

import requests
from PIL import Image, ImageOps, UnidentifiedImageError


class EvolutionService:
    """
    Serviço responsável por enviar mensagens para a Evolution API.

    As imagens são baixadas e convertidas para JPEG antes do envio,
    evitando problemas de entrega com imagens WEBP.
    """

    def __init__(self) -> None:
        self.base_url = os.getenv(
            "EVOLUTION_URL",
            "http://localhost:8080",
        ).rstrip("/")

        self.instance = os.getenv("EVOLUTION_INSTANCE")
        self.api_key = os.getenv("EVOLUTION_API_KEY")
        self.group_id = os.getenv("EVOLUTION_GROUP_ID")

        self.timeout_download = 40
        self.timeout_evolution = 90

        self._validar_configuracao()

    def _validar_configuracao(self) -> None:
        """
        Confere se todas as variáveis necessárias estão configuradas.
        """

        variaveis_ausentes = []

        if not self.instance:
            variaveis_ausentes.append("EVOLUTION_INSTANCE")

        if not self.api_key:
            variaveis_ausentes.append("EVOLUTION_API_KEY")

        if not self.group_id:
            variaveis_ausentes.append("EVOLUTION_GROUP_ID")

        if variaveis_ausentes:
            nomes = ", ".join(variaveis_ausentes)

            raise ValueError(
                f"Variáveis de ambiente ausentes: {nomes}"
            )

    def _headers(self) -> dict[str, str]:
        """
        Retorna os cabeçalhos utilizados nas requisições.
        """

        return {
            "apikey": self.api_key,
            "Content-Type": "application/json",
        }

    def _baixar_imagem(self, image_url: str) -> bytes:
        """
        Baixa a imagem usando uma URL pública.
        """

        if not image_url:
            raise ValueError("A URL da imagem está vazia.")

        if not image_url.startswith(("http://", "https://")):
            raise ValueError(
                f"URL da imagem inválida: {image_url}"
            )

        print("\n📥 Baixando imagem do produto...")
        print(f"🔗 URL: {image_url}")

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": (
                "image/avif,image/webp,image/apng,image/svg+xml,"
                "image/*,*/*;q=0.8"
            ),
            "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
        }

        response = requests.get(
            image_url,
            headers=headers,
            timeout=self.timeout_download,
            allow_redirects=True,
        )

        response.raise_for_status()

        if not response.content:
            raise ValueError(
                "A imagem foi baixada, mas o conteúdo está vazio."
            )

        content_type = response.headers.get(
            "Content-Type",
            "",
        ).lower()

        print(f"📄 Content-Type recebido: {content_type}")
        print(
            f"📦 Tamanho original: "
            f"{len(response.content)} bytes"
        )

        return response.content

    def _converter_para_jpeg(self, image_bytes: bytes) -> bytes:
        """
        Converte WEBP, PNG, AVIF ou outros formatos suportados
        pelo Pillow para JPEG.
        """

        try:
            with Image.open(io.BytesIO(image_bytes)) as imagem:
                imagem.load()

                print(f"🖼️ Formato original: {imagem.format}")
                print(f"📐 Dimensões: {imagem.width}x{imagem.height}")
                print(f"🎨 Modo original: {imagem.mode}")

                # Corrige imagens que possuem informação de rotação EXIF.
                imagem = ImageOps.exif_transpose(imagem)

                # JPEG não suporta transparência.
                if imagem.mode in ("RGBA", "LA"):
                    fundo = Image.new(
                        "RGB",
                        imagem.size,
                        (255, 255, 255),
                    )

                    if imagem.mode == "RGBA":
                        canal_alpha = imagem.getchannel("A")
                    else:
                        canal_alpha = imagem.getchannel("A")

                    fundo.paste(
                        imagem.convert("RGB"),
                        (0, 0),
                        canal_alpha,
                    )

                    imagem = fundo

                elif imagem.mode == "P":
                    if "transparency" in imagem.info:
                        imagem_rgba = imagem.convert("RGBA")

                        fundo = Image.new(
                            "RGB",
                            imagem_rgba.size,
                            (255, 255, 255),
                        )

                        fundo.paste(
                            imagem_rgba.convert("RGB"),
                            (0, 0),
                            imagem_rgba.getchannel("A"),
                        )

                        imagem = fundo
                    else:
                        imagem = imagem.convert("RGB")

                elif imagem.mode != "RGB":
                    imagem = imagem.convert("RGB")

                # Evita arquivos excessivamente grandes.
                largura_maxima = 1600
                altura_maxima = 1600

                if (
                    imagem.width > largura_maxima
                    or imagem.height > altura_maxima
                ):
                    imagem.thumbnail(
                        (largura_maxima, altura_maxima),
                        Image.Resampling.LANCZOS,
                    )

                    print(
                        "📐 Imagem redimensionada para: "
                        f"{imagem.width}x{imagem.height}"
                    )

                output = io.BytesIO()

                imagem.save(
                    output,
                    format="JPEG",
                    quality=90,
                    optimize=True,
                    progressive=False,
                )

                jpeg_bytes = output.getvalue()

                if not jpeg_bytes:
                    raise ValueError(
                        "A conversão gerou uma imagem vazia."
                    )

                print(
                    f"✅ Imagem convertida para JPEG: "
                    f"{len(jpeg_bytes)} bytes"
                )

                return jpeg_bytes

        except UnidentifiedImageError as erro:
            raise ValueError(
                "O conteúdo baixado não é uma imagem válida."
            ) from erro

    def _imagem_para_base64(self, image_url: str) -> str:
        """
        Baixa, converte e codifica a imagem JPEG em Base64.
        """

        imagem_original = self._baixar_imagem(image_url)
        imagem_jpeg = self._converter_para_jpeg(
            imagem_original
        )

        imagem_base64 = base64.b64encode(
            imagem_jpeg
        ).decode("utf-8")

        print(
            f"🔐 Base64 preparado: "
            f"{len(imagem_base64)} caracteres"
        )

        return imagem_base64

    def verificar_conexao(self) -> bool:
        """
        Verifica se a instância da Evolution está conectada.
        """

        endpoint = (
            f"{self.base_url}/instance/connectionState/"
            f"{self.instance}"
        )

        try:
            response = requests.get(
                endpoint,
                headers={
                    "apikey": self.api_key,
                },
                timeout=30,
            )

            response.raise_for_status()

            dados = response.json()

            estado = (
                dados.get("instance", {}).get("state")
                or dados.get("state")
            )

            print(f"📡 Estado da Evolution: {estado}")

            return estado == "open"

        except requests.RequestException as erro:
            print(
                "❌ Não foi possível verificar a conexão "
                f"da Evolution: {erro}"
            )
            return False

    def enviar_texto(
        self,
        texto: str,
        numero: Optional[str] = None,
    ) -> bool:
        """
        Envia uma mensagem de texto simples.
        """

        destino = numero or self.group_id

        if not texto or not texto.strip():
            print("❌ O texto da mensagem está vazio.")
            return False

        endpoint = (
            f"{self.base_url}/message/sendText/"
            f"{self.instance}"
        )

        payload = {
            "number": destino,
            "text": texto.strip(),
        }

        try:
            print("\n📤 Enviando mensagem de texto...")
            print(f"👥 Destino: {destino}")

            response = requests.post(
                endpoint,
                json=payload,
                headers=self._headers(),
                timeout=self.timeout_evolution,
            )

            print(
                f"📡 Status HTTP: "
                f"{response.status_code}"
            )
            print(
                f"📨 Resposta: "
                f"{response.text}"
            )

            response.raise_for_status()

            print("✅ Mensagem de texto aceita pela Evolution.")
            return True

        except requests.RequestException as erro:
            print(
                "❌ Erro ao enviar mensagem de texto: "
                f"{erro}"
            )
            return False

    def enviar_imagem(
        self,
        image_url: str,
        legenda: str = "",
        numero: Optional[str] = None,
    ) -> bool:
        """
        Baixa a imagem, converte para JPEG e envia pela Evolution.
        """

        destino = numero or self.group_id

        try:
            imagem_base64 = self._imagem_para_base64(
                image_url
            )

            endpoint = (
                f"{self.base_url}/message/sendMedia/"
                f"{self.instance}"
            )

            payload = {
                "number": destino,
                "mediatype": "image",
                "mimetype": "image/jpeg",
                "media": imagem_base64,
                "fileName": "produto.jpg",
                "caption": legenda or "",
            }

            print("\n📤 Enviando imagem JPEG...")
            print(f"👥 Destino: {destino}")
            print(
                f"📝 Tamanho da legenda: "
                f"{len(legenda or '')} caracteres"
            )

            response = requests.post(
                endpoint,
                json=payload,
                headers=self._headers(),
                timeout=self.timeout_evolution,
            )

            print(
                f"📡 Status HTTP: "
                f"{response.status_code}"
            )
            print(
                f"📨 Resposta da Evolution: "
                f"{response.text}"
            )

            response.raise_for_status()

            try:
                dados = response.json()
            except ValueError:
                dados = {}

            message_id = (
                dados.get("key", {}).get("id")
                if isinstance(dados, dict)
                else None
            )

            status = (
                dados.get("status")
                if isinstance(dados, dict)
                else None
            )

            if message_id:
                print(f"🆔 ID da mensagem: {message_id}")

            if status:
                print(f"📌 Status inicial: {status}")

            print(
                "✅ A imagem JPEG foi aceita pela "
                "Evolution API."
            )

            return True

        except requests.Timeout:
            print(
                "❌ O envio da imagem excedeu o tempo limite."
            )
            return False

        except requests.HTTPError as erro:
            resposta = erro.response

            if resposta is not None:
                print(
                    f"❌ Erro HTTP "
                    f"{resposta.status_code}: "
                    f"{resposta.text}"
                )
            else:
                print(f"❌ Erro HTTP: {erro}")

            return False

        except requests.RequestException as erro:
            print(
                "❌ Erro de comunicação com a "
                f"Evolution: {erro}"
            )
            return False

        except Exception as erro:
            print(
                "❌ Erro ao preparar ou enviar "
                f"a imagem: {erro}"
            )
            return False

    def enviar_promocao(
        self,
        image_url: str,
        legenda: str,
        numero: Optional[str] = None,
    ) -> bool:
        """
        Método principal usado pelo projeto para enviar a promoção.
        """

        if not image_url:
            print(
                "⚠️ Nenhuma imagem encontrada. "
                "Enviando somente o texto."
            )

            return self.enviar_texto(
                texto=legenda,
                numero=numero,
            )

        return self.enviar_imagem(
            image_url=image_url,
            legenda=legenda,
            numero=numero,
        )


# Compatibilidade caso o projeto importe com outro nome.
Evolution = EvolutionService