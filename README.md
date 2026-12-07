# Casal das Ofertas

A Python application that publishes scheduled affiliate offers to a WhatsApp group. The operator manages the queue in Google Sheets, Gemini writes a caption for each offer, and the Evolution API sends the product image and caption to WhatsApp.

## How an offer reaches the group

1. The scheduler reads the spreadsheet and selects rows marked `Pendente` whose scheduled time matches the current minute on the host computer.
2. It marks each selected offer as `Processando` and uses the image URL from the sheet. If the cell is empty, it tries to extract an image from the product page.
3. Gemini generates the caption from the offer details. The application appends the coupon code if one was provided.
4. After the Evolution API confirms the send request, the application marks the row as `Enviado`. On failure, check `Status` and `Observação` for details. Check the group before rescheduling to avoid duplicate posts.

## Windows setup

### 1. Install the application

Install Git and Python 3.11 or later. Open PowerShell and run:

~~~powershell
git clone https://github.com/RafaelBottecchia200/casal-das-ofertas.git
cd casal-das-ofertas
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
~~~

### 2. Connect your accounts

Enable the Google Sheets API in Google Cloud and create a service account. Save its JSON key as `google_credentials.json` in the project folder. Share the spreadsheet with the service account email and grant it **Editor** access.

Open your local `.env` and set the following values. Keep the file and the service account key on the computer running the scheduler.

| Variable | Value |
| --- | --- |
| `GOOGLE_CREDENTIALS` | Path to the service account JSON file |
| `GOOGLE_SHEET_ID` | Part of the spreadsheet URL between `/d/` and `/edit` |
| `GOOGLE_WORKSHEET` | Exact name of the worksheet tab |
| `GEMINI_API_KEY` | Your Gemini API key from Google AI Studio |
| `EVOLUTION_URL` | Base URL of your running Evolution API service |
| `EVOLUTION_INSTANCE` | Name of the instance connected to WhatsApp |
| `EVOLUTION_API_KEY` | API key for your Evolution service |
| `EVOLUTION_GROUP_ID` | Destination WhatsApp group ID. Use a test group for your first run. |

### 3. Schedule your first offer

Paste this tab-separated header row into cell A1. Keep the Portuguese names and accents exactly as shown because the application looks up columns by name.

~~~text
ID	Nome	Preço Antigo	Preço Atual	Link	Categoria	Imagem	Cupom	Horário	Status	Observação
~~~

On the next row, enter a unique ID, product name, original price, current price, affiliate link and category. Set `Horário` to plain text in 24-hour format (for example, `18:05`) and `Status` to `Pendente`. You can provide a direct image URL in `Imagem` and a coupon code in `Cupom`. Leave `Observação` available for the scheduler.

### 4. Start the scheduler

From the project folder, run:

~~~powershell
.\.venv\Scripts\python.exe main.py
~~~

Keep one instance running while offers are scheduled. The scheduler waits 30 seconds between cycles and uses the computer’s local time. Press **Ctrl+C** to stop it.
