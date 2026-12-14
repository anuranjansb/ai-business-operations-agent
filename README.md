# AI Business Operations Agent

An AI-assisted business operations automation system that processes orders from a CSV file, creates orders through a browser-based dashboard, generates PDF invoices, verifies successful completion, and handles duplicate orders and failures.

The project demonstrates how business workflows can be automated while keeping humans in control of high-value transactions.

## 🚀 Features

- **Automated Order Processing:** Reads order data from a CSV file and creates orders through a web dashboard.
- **Browser Automation:** Uses Playwright to interact with the dashboard and submit orders.
- **Invoice Generation:** Automatically generates PDF invoices for successfully processed orders.
- **Duplicate Detection:** Prevents duplicate orders from being created during repeated runs.
- **Verification:** Checks that orders are saved correctly and invoices are generated.
- **Failure Recovery:** Detects orders that were already created before a failure and resumes processing without duplicating them.
- **Human-in-the-Loop Approval:** Pauses for approval before processing high-value orders.
- **Dashboard:** Provides a simple interface to view and create orders.

## 🛠️ Tech Stack

- Python
- FastAPI
- SQLite
- Playwright
- HTML and CSS
- ReportLab

## 📁 Project Structure

```text
ai-business-operations-agent/
├── app/
│   ├── __init__.py
│   ├── database.py
│   ├── invoice_generator.py
│   ├── main.py
│   ├── operator.py
│   ├── static/
│   │   └── style.css
│   └── templates/
│       └── dashboard.html
├── data/
│   └── orders.csv
├── invoices/
├── requirements.txt
├── test_invoice.py
└── README.md
```

## ⚙️ Setup and Installation

### 1. Clone the repository

```bash
git clone https://github.com/anuranjansb/ai-business-operations-agent.git
cd ai-business-operations-agent
```

### 2. Create a virtual environment

**Windows (PowerShell):**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, you can use Command Prompt instead:

```cmd
venv\Scripts\activate.bat
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the dashboard

```bash
uvicorn app.main:app --reload
```

Open the dashboard in your browser:

http://127.0.0.1:8000

### 5. Run the automation

Keep the dashboard server running. Open a second terminal, activate the virtual environment, and run:

```bash
python -m app.operator
```

The operator reads the CSV file, processes orders, requests approval for high-value orders, verifies saved orders, and generates invoices.

## 🔄 Workflow

1. Read order records from `data/orders.csv`.
2. Check whether each order has already been processed.
3. Request human approval for high-value orders.
4. Create the order through the browser dashboard.
5. Verify that the order was successfully saved.
6. Generate a PDF invoice.
7. Record the result and handle any failures or previously created orders.

## 🧪 Testing

Run the invoice test with:

```bash
python test_invoice.py
```

To test duplicate handling, run the operator again after processing the CSV. Previously created orders should be skipped.

## 📄 Output

Generated invoices are stored in the `invoices/` directory.

Each invoice uses the corresponding business order ID as its invoice number.

The SQLite database is stored at:

```text
data/orders.db
```

## 🔐 Safety and Human Control

- High-value orders require human approval before processing.
- Duplicate orders are detected to reduce repeated transactions.
- Existing orders are checked during recovery after failures.
- The project uses synthetic order data and does not require real customer credentials.

## 🎥 Demo

**Demo video:** (https://drive.google.com/file/d/145iZshczWOj4slwc6GDiLJ8pkZasjUcG/view?usp=sharing)

The demonstration covers order processing, human approval, invoice generation, duplicate detection, and failure recovery.

## 📝 Engineering Notes

This project explores reliable business workflow automation using browser interaction, persistent storage, verification, and recovery logic.

A key design consideration is separating the internal database ID from the business order ID, allowing orders to be uniquely stored while retaining their original identifiers for invoices and reporting.

## 👨‍💻 Author

**Anuranjan SB**

- GitHub: [@anuranjansb](https://github.com/anuranjansb)
- Portfolio: [anuranjansb.github.io/portfolio](https://anuranjansb.github.io/portfolio/)

---

*Built as an AI engineering internship project focused on reliable, human-controlled business process automation.*
