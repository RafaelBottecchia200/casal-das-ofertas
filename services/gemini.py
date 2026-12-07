import os

from dotenv import load_dotenv
from google import genai


load_dotenv()


class GeminiService:

    def __init__(self):

        api_key = os.getenv(
            "GEMINI_API_KEY"
        )

        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY não foi encontrada "
                "no arquivo .env"
            )

        self.client = genai.Client(
            api_key=api_key
        )

        self.model = "gemini-3.1-flash-lite"

    def gerar_promocao(
        self,
        promocao,
    ):

        nome = str(
            promocao.get("Nome", "")
        ).strip()

        preco_antigo = str(
            promocao.get("Preço Antigo", "")
        ).strip()

        preco_atual = str(
            promocao.get("Preço Atual", "")
        ).strip()

        link = str(
            promocao.get("Link", "")
        ).strip()

        categoria = str(
            promocao.get("Categoria", "")
        ).strip()

        if not nome:
            raise ValueError(
                "O nome do produto está vazio."
            )

        if not preco_antigo:
            raise ValueError(
                "O preço antigo está vazio."
            )

        if not preco_atual:
            raise ValueError(
                "O preço atual está vazio."
            )

        if not link:
            raise ValueError(
                "O link do produto está vazio."
            )

        prompt = f"""
Você é o redator oficial do Casal das Ofertas, um canal brasileiro
de promoções e ofertas.

Sua tarefa é criar uma mensagem MUITO CURTA para divulgar uma oferta
em um grupo de WhatsApp.

DADOS DO PRODUTO:

Nome:
{nome}

Preço antigo:
{preco_antigo}

Preço atual:
{preco_atual}

Categoria:
{categoria}

Link:
{link}

REGRAS:

1. Escreva em português do Brasil.

2. A mensagem deve ser CURTA, DIRETA e chamativa.

3. NÃO escreva uma descrição longa do produto.

4. NÃO liste benefícios ou características do produto.

5. NÃO escreva informações sobre envio.

6. NÃO escreva informações sobre compra segura.

7. NÃO escreva frases como "Garanta o seu antes que acabe".

8. NÃO escreva "Promoção sujeita a alteração".

9. O link deve aparecer OBRIGATORIAMENTE no final da mensagem.

10. O link deve aparecer exatamente como foi fornecido.

11. NÃO altere, encurte ou invente o link.

12. Calcule corretamente o percentual de desconto com base no preço antigo
e no preço atual.

13. Use exatamente esta estrutura:

[UMA FRASE CURTA E CHAMATIVA RELACIONADA AO PRODUTO OU À OCASIÃO]

[EMOJI RELACIONADO AO PRODUTO] [NOME DO PRODUTO]

✅ [PERCENTUAL]% OFF
🔥 DE [PREÇO ANTIGO] | POR [PREÇO ATUAL] no Pix

🔗 [LINK]

14. A primeira frase deve ser curta, criativa e relacionada ao produto.

Exemplos:

PARA OS DIAS DE CALOR

IDEAL PARA SUA COZINHA

DEIXE SUA CASA MAIS ORGANIZADA

PERFEITO PARA O DIA A DIA

ACHADINHO PARA QUEM AMA PRATICIDADE

15. A primeira frase deve estar em letras maiúsculas.

16. Use no máximo 2 emojis antes do link.

17. Não use hashtags.

18. Não use markdown.

19. Não invente informações sobre o produto.

20. Retorne SOMENTE a mensagem da promoção.

21. NÃO escreva cupom de desconto.

22. O sistema adicionará o cupom automaticamente depois da mensagem,
caso exista um cupom informado na planilha.

EXEMPLO:

PARA OS DIAS DE CALOR

🩳 Kit 4 Short Linho

✅ 50% OFF
🔥 DE 239,90 | POR 117,70 no Pix

🔗 https://example.com/oferta
"""

        resposta = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
        )

        if not resposta.text:
            raise ValueError(
                "O Gemini retornou uma resposta vazia."
            )

        return resposta.text.strip()