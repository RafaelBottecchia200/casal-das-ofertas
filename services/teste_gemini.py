from google_sheets.sheets import GoogleSheets
from services.gemini import GeminiService


def main():

    print("=" * 50)
    print("🤖 TESTE DO GEMINI")
    print("=" * 50)

    google = GoogleSheets()

    promocao = google.buscar_pendente()

    if promocao is None:

        print("❌ Nenhuma promoção pendente encontrada.")

        return

    print()
    print("📦 Produto encontrado:")
    print(promocao["Nome"])

    print()
    print("🤖 Gerando legenda com Gemini...")

    gemini = GeminiService()

    texto = gemini.gerar_promocao(
        promocao
    )

    print()
    print("=" * 50)
    print("🔥 LEGENDA GERADA")
    print("=" * 50)
    print()
    print(texto)
    print()
    print("=" * 50)


if __name__ == "__main__":
    main()