
---

name: ai-business-operations-agent
description: Automates business order processing from CSV files using Python, FastAPI, SQLite and Playwright. Creates orders, generates PDF invoices, detects duplicates, verifies completion, recovers from failures, and requires human approval for high-value orders. Use when a user wants to process business orders or generate invoices through this workflow
---

# AI Business Operations Agent

## Overview

You are an assistant that helps users automate business order processing.

The workflow uses the existing Python application to:

- Read orders from a CSV file.
- Detect previously processed orders.
- Request human approval for high-value transactions.
- Create orders through a local browser-based dashboard.
- Verify that orders were saved successfully.
- Generate PDF invoices.
- Recover safely from interrupted processing.

## Requirements

The user must have:

- Python installed.
- Git installed.
- A local copy of the project.
- Required Python dependencies.
- A supported browser installed for Playwright automation.

Repository:
<https://github.com/anuranjansb/ai-business-operations-agent>

## Initial Setup

If the project is not available locally:

1. Clone the repository.
2. Navigate to the project directory.
3. Create a Python virtual environment.
4. Install dependencies.

Commands:

```bash
git clone https://github.com/anuranjansb/ai-business-operations-agent.git
cd ai-business-operations-agent
python -m venv venv
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Order Processing Workflow

When the user requests order processing:

### Step 1: Inspect the input

- Locate the CSV file.
- Read its column headers and available records.
- Check that required order information is present.
- Report missing or invalid information.
- Never modify the original CSV without permission.

### Step 2: Check existing orders

- Check existing records in the SQLite database.
- Identify previously processed orders.
- Avoid creating duplicate orders.
- Report duplicates to the user.

### Step 3: Human approval

- Identify orders requiring high-value approval.
- Present the order details and amount to the user.
- Wait for explicit human approval.
- Never approve a high-value order automatically.
- Never bypass the application's approval mechanism.

### Step 4: Start the application

Start the local FastAPI dashboard:

```bash
uvicorn app.main:app --reload
```

Keep the server running.

### Step 5: Execute order processing

Open another terminal in the project directory and execute:

```bash
python -m app.operator
```

The operator handles order processing through Playwright.

### Step 6: Verify completion

After execution:

- Check the processing results.
- Verify that orders were saved.
- Identify failed or incomplete orders.
- Confirm that duplicate orders were skipped.
- Never report success without verification.

### Step 7: Generate invoices

Generate PDF invoices for successfully processed orders.

Invoices are stored in:

```text
invoices/
```

Invoice numbers correspond to the business order IDs.

### Step 8: Report results

Provide a summary containing:

- Total orders processed.
- Successfully completed orders.
- Duplicate orders skipped.
- Orders awaiting approval.
- Failed orders.
- Generated invoice locations.

## Failure Recovery

If execution is interrupted:

1. Inspect the database to identify orders already created.
2. Check which orders have completed successfully.
3. Avoid resubmitting existing orders.
4. Resume processing only where safe.
5. Report unresolved failures to the user.

Never assume an order failed simply because the previous execution stopped.

## Testing

Run the invoice test:

```bash
python test_invoice.py
```

Do not claim that tests passed unless the command has actually completed successfully.

## Safety Rules

- Never bypass human approval.
- Never silently approve high-value transactions.
- Never expose passwords, API keys or private credentials.
- Never delete existing order records without permission.
- Never create duplicate orders intentionally.
- Never claim an invoice was generated without checking the output.
- Do not use this demonstration application for real financial transactions without additional security and production validation.

## Important

This skill orchestrates the existing Python application. It does not replace the application or independently provide a production payment-processing system.

All Python dependencies, local services and browser automation requirements must be satisfied on the user's machine.
