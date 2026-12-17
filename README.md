# Batch 16 – JSON and XML Parser

## 1. Project Overview

This project implements a Python-based semi-structured data ingestion solution for pharmaceutical supply chain operations.

It processes cold-chain shipment telemetry received in JSON format and supplier Advance Shipping Notice (ASN) records received in XML format.

The extracted and transformed data is prepared and loaded into PostgreSQL staging tables for downstream processing and analysis.

## 2. Business Objective

The objective is to automate the extraction, parsing, validation, and database ingestion of semi-structured pharmaceutical supply chain data.

The solution focuses on:

- Processing JSON-based cold-chain shipment telemetry.
- Parsing XML-based supplier ASN records.
- Flattening nested JSON and XML structures into structured records.
- Evaluating temperature compliance against defined safety limits.
- Preparing structured records for PostgreSQL storage.
- Maintaining application logs for execution monitoring and troubleshooting.

## 3. Technologies Used

- Python
- JSON
- XML
- PostgreSQL
- SQL
- Python Virtual Environment

## 4. Project Structure

```text
batch16-json-xml-parser/
│
├── config/
│   ├── settings.examples.ini
│   └── settings.ini
│
├── data/
│   └── incoming/
│       ├── cold_chain_telemetry.json
│       └── supplier_asn.xml
│
├── logs/
│
├── sql/
│   └── create_semi_structured_tables.sql
│
├── src/
│   ├── parse_json_telemetry.py
│   └── parse_xml_asn.py
│
├── .gitignore
├── README.md
└── requirements.txt
```

## 5. Project Components

| Component | Description |
|---|---|
| `parse_json_telemetry.py` | Processes JSON cold-chain telemetry records. |
| `parse_xml_asn.py` | Parses supplier ASN records from XML files. |
| `cold_chain_telemetry.json` | Input JSON telemetry data. |
| `supplier_asn.xml` | Input supplier ASN data. |
| `create_semi_structured_tables.sql` | SQL script for database table creation. |
| `settings.ini` | Local database and application configuration. |
| `settings.examples.ini` | Sample configuration template. |
| `requirements.txt` | Python dependency list. |
| `logs/` | Application execution logs. |

## 6. Installation

Clone the repository:

```bash
git clone https://github.com/akshaya-na/batch16-json-xml-parser.git
```

Navigate into the project:

```bash
cd batch16-json-xml-parser
```

Create a virtual environment:

```bash
python3 -m venv venv
```

Activate the virtual environment:

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## 7. Configuration

1. Navigate to the `config/` directory.
2. Refer to `settings.examples.ini` as the configuration template.
3. Create or update your local `settings.ini`.
4. Configure PostgreSQL connection details and input file paths.
5. Ensure PostgreSQL is running and the required database is available.

**Security Note:** The actual `settings.ini` file contains local configuration and must not be committed to GitHub. Only `settings.examples.ini` should be shared.

## 8. Database Setup

1. Ensure PostgreSQL is installed and running.
2. Create the required database.
3. Configure the database connection in `config/settings.ini`.
4. Execute the SQL initialization script:

```text
sql/create_semi_structured_tables.sql
```

The parser scripts also initialize or verify their required staging table schemas during execution.

## 9. Execution

The project contains two independent Python parsing scripts.

**JSON Cold-Chain Telemetry Parser**

```bash
python src/parse_json_telemetry.py
```

Processes JSON shipment metadata and sensor readings, evaluates temperature compliance, and loads structured records into PostgreSQL.

**XML Supplier ASN Parser**

```bash
python src/parse_xml_asn.py
```

Extracts supplier shipment metadata and ASN line items, prepares structured records, and loads them into PostgreSQL.

## 10. Execution Results and Validation

Both parser scripts were executed successfully, with PostgreSQL connections established and database loading completed.

### A. JSON Cold-Chain Telemetry Parser

**Execution Status: SUCCESS**

| Processing Metric | Result |
|---|---:|
| Shipment records loaded | 2 |
| Flattened sensor readings | 4 |
| Temperature excursions detected | 2 |
| Records persisted to PostgreSQL | 4 |
| Database connection | Successful |

**Processing workflow:**

1. Read application configuration.
2. Establish PostgreSQL connection.
3. Initialize or verify staging table schema.
4. Read JSON telemetry input.
5. Flatten shipment metadata and sensor readings.
6. Evaluate temperature compliance.
7. Load structured records into PostgreSQL.

### B. XML Supplier ASN Parser

**Execution Status: SUCCESS**

| Processing Metric | Result |
|---|---:|
| ASN line items extracted | 3 |
| Total shipped vials | 230 |
| Records persisted to PostgreSQL | 3 |
| Total shipment valuation | $162,600.00 |
| Database connection | Successful |

**Processing workflow:**

1. Read application configuration.
2. Establish PostgreSQL connection.
3. Initialize or verify staging table schema.
4. Read XML supplier ASN input.
5. Flatten supplier metadata and line items.
6. Prepare structured ASN records.
7. Load records into PostgreSQL.

### Execution Summary

| Parser | Records Processed | Records Persisted | Status |
|---|---:|---:|---|
| JSON Telemetry | 4 readings | 4 | SUCCESS |
| XML Supplier ASN | 3 line items | 3 | SUCCESS |

Both scripts reported successful completion and released their database connection resources.

*Results represent the supplied test input files and the execution logs.*

## 11. Logging

Application execution logs are maintained in the `logs/` directory.

The logs capture:

- Execution start and completion timestamps.
- Configuration and database connection status.
- Input file loading.
- Data extraction and transformation steps.
- Business validation results.
- PostgreSQL loading status.
- Final execution status.

Log files are excluded from Git version control.

## 12. Git Workflow

The project uses Git for version control.

**Feature branch:**

```text
feature/json-xml-parsing
```

**Initial commit message:**

```text
feat: parse semi-structured feeds
```

## 13. Expected Outcome

The solution transforms incoming JSON and XML pharmaceutical supply chain records into structured data suitable for PostgreSQL storage.

It demonstrates semi-structured data parsing, nested data flattening, temperature compliance evaluation, database integration, and execution logging.

## 14. Author

**Akshaya N. A.**

Batch 16 – Python Task
