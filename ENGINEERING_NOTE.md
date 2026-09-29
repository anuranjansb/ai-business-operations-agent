# Engineering Note — AI Business Operations Agent

## 1. Project Overview

The AI Business Operations Agent automates order processing using a CSV file, a browser-based dashboard, a SQLite database, and PDF invoice generation.

The system reads orders, creates them through the dashboard, verifies that they were saved, generates invoices, and handles duplicate orders and failures. Human approval is required before processing high-value orders.

The main engineering objective was to build a workflow that is reliable, verifiable, recoverable, and keeps humans in control of important decisions.

## 2. Architecture

The application is divided into four main components:

- **FastAPI Dashboard:** Provides the interface for creating and viewing orders.
- **SQLite Database:** Stores order records persistently and prevents duplicate business order IDs.
- **Playwright Operator:** Reads the CSV file, interacts with the dashboard, verifies orders, and handles recovery.
- **Invoice Generator:** Creates PDF invoices for processed orders.

### Workflow

1. Read order records from the CSV file.
2. Check whether an order already exists.
3. Pause for human approval if the order exceeds the configured high-value threshold.
4. Create the order through the dashboard.
5. Verify that the order was saved.
6. Generate the invoice.
7. Record the result and continue processing.

## 3. Key Engineering Decisions

### Separate Internal IDs and Business Order IDs

The database uses an internal integer ID as its primary key and a separate business order ID, such as `ORD-001`.

This allows the system to maintain database-level identity while preserving the original order reference for invoices and reporting.

### Duplicate Detection

Before creating an order, the operator checks whether its business order ID already exists.

This prevents repeated runs from creating duplicate orders and allows previously processed records to be skipped.

### Verification

After submitting an order, the operator checks the dashboard/API to confirm that the order was successfully saved.

Invoice generation is handled separately from order creation so that the system can distinguish between an order being created and its invoice being generated.

### Failure Recovery

If a failure occurs after an order is saved, the next run checks whether that order already exists.

This allows the operator to avoid creating the same order again and continue processing without duplicating the record.

### Human-in-the-Loop Approval

High-value orders require explicit human approval before processing.

This prevents the automation from independently proceeding with transactions that require human oversight.

## 4. Failure Handling and Testing

The system was tested using synthetic order data.

| Test | Expected behavior |
|---|---|
| Normal order processing | Create and verify the order, then generate its invoice |
| Duplicate order | Skip the existing order |
| High-value order | Request human approval |
| Failure after order creation | Detect the existing order during recovery |
| Repeated execution | Avoid creating duplicate orders |

A simulated failure after order creation was used to test recovery. On a subsequent run, the operator detected the previously saved order rather than creating a duplicate.

## 5. Limitations and Future Improvements

- The application currently uses a local SQLite database and is intended for a single-user demonstration.
- Human approval is handled through the operator's interactive workflow.
- Recovery is based on checking whether an order already exists; invoice generation and order creation are not one atomic transaction.
- The current system processes structured CSV input rather than arbitrary business documents.

Potential improvements include a dedicated approval dashboard, structured logging, automated retry policies, stronger transaction handling, and support for additional business workflows.

## 6. Conclusion

This project demonstrates a practical approach to business process automation that combines browser interaction, persistent storage, verification, invoice generation, and human oversight.

The central design principle is that automation should not only perform actions but also verify outcomes, recognize partial failures, and recover without creating duplicate business records.

## Author

**Anuranjan SB**

GitHub: https://github.com/anuranjansb/ai-business-operations-agent

Portfolio: https://anuranjansb.github.io/portfolio/
