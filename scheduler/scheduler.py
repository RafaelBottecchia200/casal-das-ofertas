import time
from datetime import datetime

from google_sheets.sheets import GoogleSheets
from services.evolution import EvolutionService
from services.gemini import GeminiService
from services.product_image_extractor import (
    ProductImageExtractor,
)


class Scheduler:

    def __init__(self):

        self.google = GoogleSheets()
        self.gemini = GeminiService()
        self.evolution = EvolutionService()
        self.image_extractor = ProductImageExtractor()

    def verificar_promocoes(self):

        agora = datetime.now()
        horario_atual = agora.strftime("%H:%M")

        print(
            f"[{horario_atual}] 🔍 Verificando promoções..."
        )

        promocoes = self.google.listar_promocoes()

        for promocao in promocoes:

            status = str(
                promocao.get("Status", "")
            ).strip()

            horario = str(
                promocao.get("Horário", "")
            ).strip()

            if status.lower() != "pendente":
                continue

            if horario != horario_atual:
                continue

            self.processar_promocao(
                promocao
            )

    def processar_promocao(
        self,
        promocao,
    ):

        id_promocao = promocao["ID"]

        nome = str(
            promocao.get("Nome", "")
        ).strip()

        link_produto = str(
            promocao.get("Link", "")
        ).strip()

        imagem_manual = str(
            promocao.get("Imagem", "")
        ).strip()

        cupom = str(
            promocao.get("Cupom", "")
        ).strip()

        print()
        print("=" * 60)
        print("🚨 HORÁRIO DA PROMOÇÃO!")
        print("=" * 60)
        print(f"📦 Produto: {nome}")
        print(f"🆔 ID: {id_promocao}")
        print(
            f"⏰ Horário: "
            f"{promocao.get('Horário', '')}"
        )

        if cupom:
            print(
                f"🎟️ Cupom informado: {cupom}"
            )
        else:
            print(
                "🎟️ Promoção sem cupom."
            )

        print("=" * 60)

        imagem_automatica = False

        try:

            self.google.alterar_status(
                id_promocao,
                "Processando",
            )

            self.google.adicionar_observacao(
                id_promocao,
                "",
            )

            print()
            print(
                "🔄 Status alterado para Processando!"
            )

            if not link_produto:
                raise ValueError(
                    "A coluna Link está vazia."
                )

            if not link_produto.startswith(
                ("http://", "https://")
            ):
                raise ValueError(
                    "A coluna Link não contém uma URL válida."
                )

            if imagem_manual:

                imagem_url = imagem_manual

                print()
                print(
                    "🖼️ Usando a imagem informada "
                    "manualmente na planilha."
                )

            else:

                imagem_url = (
                    self.image_extractor.obter_imagem(
                        link_produto
                    )
                )

                imagem_automatica = True

                print()
                print(
                    "✅ Imagem extraída automaticamente!"
                )

            if not imagem_url:
                raise RuntimeError(
                    "Nenhuma imagem foi encontrada "
                    "para a promoção."
                )

            if not imagem_url.startswith(
                ("http://", "https://")
            ):
                raise ValueError(
                    "A imagem encontrada não contém "
                    "uma URL válida."
                )

            print()
            print("=" * 60)
            print("🖼️ URL DA IMAGEM")
            print("=" * 60)
            print(imagem_url)
            print("=" * 60)

            print()
            print(
                "🤖 Gerando legenda com Gemini..."
            )

            texto = self.gemini.gerar_promocao(
                promocao
            )

            if not texto:
                raise ValueError(
                    "O Gemini retornou uma legenda vazia."
                )

            print()
            print(
                f"🎟️ Cupom lido da planilha: '{cupom}'"
            )

            if cupom:

                texto = texto.rstrip()

                texto += (
                    "\n\n"
                    f"🎟️ Cupom de desconto: *{cupom}*"
                )

                print(
                    "✅ Cupom adicionado ao final "
                    "da legenda."
                )

            print()
            print("=" * 60)
            print("📝 LEGENDA FINAL")
            print("=" * 60)
            print()
            print(texto)
            print()
            print("=" * 60)

            print()
            print(
                "📲 Enviando promoção para o WhatsApp..."
            )

            envio_confirmado = (
                self.evolution.enviar_promocao(
                    image_url=imagem_url,
                    legenda=texto,
                )
            )

            if not envio_confirmado:
                raise RuntimeError(
                    "A Evolution não confirmou o envio."
                )

            print()
            print(
                "✅ Evolution API aceitou a promoção!"
            )

            self.google.alterar_status(
                id_promocao,
                "Enviado",
            )

            if imagem_automatica:

                observacao = (
                    "Promoção enviada com imagem "
                    "extraída automaticamente."
                )

            else:

                observacao = (
                    "Promoção enviada com imagem "
                    "informada manualmente."
                )

            if cupom:
                observacao += (
                    f" Cupom utilizado: {cupom}."
                )

            self.google.adicionar_observacao(
                id_promocao,
                observacao,
            )

            print(
                "✅ Status alterado para Enviado!"
            )

            print(
                "✅ Observação registrada na coluna correta!"
            )

        except Exception as erro:

            mensagem_erro = str(
                erro
            )

            print()
            print("=" * 60)
            print("❌ ERRO AO PROCESSAR PROMOÇÃO")
            print("=" * 60)
            print(
                f"📦 Produto: {nome}"
            )
            print(
                f"🆔 ID: {id_promocao}"
            )
            print(
                f"⚠️ Erro: {mensagem_erro}"
            )
            print("=" * 60)

            try:

                self.google.alterar_status(
                    id_promocao,
                    "Erro",
                )

                self.google.adicionar_observacao(
                    id_promocao,
                    mensagem_erro[:500],
                )

                print()
                print(
                    "📝 Erro registrado na planilha."
                )

            except Exception as erro_planilha:

                print()
                print(
                    "❌ Não foi possível registrar "
                    "o erro na planilha:"
                )

                print(
                    erro_planilha
                )

        finally:

            print()
            print(
                "🏁 Processamento finalizado."
            )
            print()

    def iniciar(self):

        print("=" * 60)
        print(
            "🤖 CASAL DAS OFERTAS - AGENDADOR"
        )
        print("=" * 60)
        print()
        print(
            "🚀 Sistema iniciado!"
        )
        print(
            "⏱️ Verificando promoções a cada 30 segundos."
        )
        print()

        while True:

            try:

                self.verificar_promocoes()

                time.sleep(30)

            except KeyboardInterrupt:

                print()
                print(
                    "🛑 Sistema encerrado pelo usuário."
                )

                break

            except Exception as erro:

                print()
                print(
                    f"❌ Erro geral do agendador: {erro}"
                )
                print(
                    "🔄 Tentando novamente em 30 segundos..."
                )

                time.sleep(30)