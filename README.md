# Casal das Ofertas

O sistema lê ofertas agendadas no Google Sheets, gera a legenda com o Gemini e envia imagem e texto ao grupo de WhatsApp pela Evolution API.

## Instalação no Windows

1. Instale Python 3.11 ou superior e Git. Abra o PowerShell e execute os comandos abaixo.

~~~powershell
git clone https://github.com/RafaelBottecchia200/casal-das-ofertas.git
cd casal-das-ofertas
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
~~~

2. No Google Cloud, habilite a Google Sheets API e crie uma conta de serviço. Salve a chave JSON na pasta do projeto como google_credentials.json. Compartilhe a planilha com o e-mail da conta de serviço como Editor.
3. No arquivo .env, preencha GOOGLE_SHEET_ID com o trecho da URL entre /d/ e /edit. Em GOOGLE_WORKSHEET, informe o nome exato da aba. Preencha GEMINI_API_KEY com sua chave do Google AI Studio.
4. Com a Evolution API em execução e o WhatsApp conectado, preencha EVOLUTION_URL com o endereço do serviço, EVOLUTION_INSTANCE com o nome da instância, EVOLUTION_API_KEY com a chave e EVOLUTION_GROUP_ID com o identificador do grupo. Para o primeiro envio, use um grupo de teste.
5. Cole os cabeçalhos abaixo na célula A1 da aba, preservando os acentos.

~~~text
ID	Nome	Preço Antigo	Preço Atual	Link	Categoria	Imagem	Cupom	Horário	Status	Observação
~~~

6. Cadastre uma oferta com ID único, nome, preços, link de afiliado e categoria. Em Horário, use texto simples no formato HH:MM, por exemplo 18:05. Coloque Pendente em Status. Imagem pode conter uma URL direta ou ficar vazia para tentar a extração automática. Cupom é opcional.
7. Na pasta do projeto, execute o comando abaixo. Mantenha uma única instância aberta e confira o relógio do computador. Para encerrar, pressione Ctrl+C.

~~~powershell
.\.venv\Scripts\python.exe main.py
~~~

## Como uma oferta é enviada

A cada ciclo, o agendador busca linhas pendentes cujo horário coincide com o minuto atual. Marca a oferta como Processando, obtém a imagem, pede a legenda ao Gemini e acrescenta o cupom quando preenchido. A Evolution API recebe a imagem e a legenda. Quando confirma o pedido, o sistema registra Enviado. Em caso de falha, consulte Status e Observação. Antes de reagendar uma oferta, confira o grupo para evitar duplicação. O agendador espera 30 segundos entre ciclos.

As credenciais ficam no .env e no JSON local. Quem clonar o projeto deve configurar suas próprias integrações.
