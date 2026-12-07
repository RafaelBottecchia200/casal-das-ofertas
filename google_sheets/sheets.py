import os

import gspread
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials


load_dotenv()


class GoogleSheets:

    def __init__(self):

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets"
        ]

        caminho_credenciais = os.getenv(
            "GOOGLE_CREDENTIALS"
        )

        sheet_id = os.getenv(
            "GOOGLE_SHEET_ID"
        )

        worksheet_name = os.getenv(
            "GOOGLE_WORKSHEET"
        )

        if not caminho_credenciais:
            raise ValueError(
                "GOOGLE_CREDENTIALS não foi encontrada "
                "no arquivo .env"
            )

        if not sheet_id:
            raise ValueError(
                "GOOGLE_SHEET_ID não foi encontrada "
                "no arquivo .env"
            )

        if not worksheet_name:
            raise ValueError(
                "GOOGLE_WORKSHEET não foi encontrada "
                "no arquivo .env"
            )

        creds = Credentials.from_service_account_file(
            caminho_credenciais,
            scopes=scopes,
        )

        client = gspread.authorize(
            creds
        )

        spreadsheet = client.open_by_key(
            sheet_id
        )

        self.sheet = spreadsheet.worksheet(
            worksheet_name
        )

    def listar_promocoes(self):
        """
        Retorna todas as promoções da planilha.

        Os nomes das chaves são obtidos diretamente
        dos cabeçalhos da primeira linha.
        """

        return self.sheet.get_all_records()

    def buscar_pendente(self):
        """
        Retorna a primeira promoção com status Pendente.
        """

        promocoes = self.listar_promocoes()

        for promocao in promocoes:

            status = str(
                promocao.get("Status", "")
            ).strip()

            if status.lower() == "pendente":
                return promocao

        return None

    def _obter_numero_coluna(
        self,
        nome_coluna,
    ):
        """
        Localiza uma coluna pelo nome do cabeçalho.

        Isso evita depender de números fixos como:
        coluna 10, coluna 11 etc.
        """

        cabecalhos = self.sheet.row_values(1)

        nome_procurado = str(
            nome_coluna
        ).strip().lower()

        for indice, cabecalho in enumerate(
            cabecalhos,
            start=1,
        ):
            cabecalho_normalizado = str(
                cabecalho
            ).strip().lower()

            if cabecalho_normalizado == nome_procurado:
                return indice

        raise ValueError(
            f"A coluna '{nome_coluna}' não foi encontrada "
            "na primeira linha da planilha."
        )

    def _obter_numero_linha(
        self,
        id_promocao,
    ):
        """
        Localiza a linha da promoção pelo ID.
        """

        registros = self.sheet.get_all_records()

        for numero_linha, promocao in enumerate(
            registros,
            start=2,
        ):
            id_planilha = str(
                promocao.get("ID", "")
            ).strip()

            if id_planilha == str(id_promocao).strip():
                return numero_linha

        return None

    def alterar_status(
        self,
        id_promocao,
        novo_status,
    ):
        """
        Altera o status da promoção.
        """

        numero_linha = self._obter_numero_linha(
            id_promocao
        )

        if numero_linha is None:
            print(
                f"⚠️ Promoção com ID {id_promocao} "
                "não encontrada."
            )
            return False

        numero_coluna = self._obter_numero_coluna(
            "Status"
        )

        self.sheet.update_cell(
            numero_linha,
            numero_coluna,
            novo_status,
        )

        return True

    def adicionar_observacao(
        self,
        id_promocao,
        observacao,
    ):
        """
        Escreve na coluna Observação.

        A coluna é localizada pelo nome, portanto não
        importa se ela está na posição J, K ou outra.
        """

        numero_linha = self._obter_numero_linha(
            id_promocao
        )

        if numero_linha is None:
            print(
                f"⚠️ Promoção com ID {id_promocao} "
                "não encontrada."
            )
            return False

        numero_coluna = self._obter_numero_coluna(
            "Observação"
        )

        self.sheet.update_cell(
            numero_linha,
            numero_coluna,
            observacao,
        )

        return True