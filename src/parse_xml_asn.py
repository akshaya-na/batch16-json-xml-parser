
# ============================================================
# BATCH 16 - PYTHON TASK 4
#
# Script Name: parse_xml_asn.py
#
# Objective:
# To parse supplier Advance Shipping Notice (ASN) XML data,
# flatten nested line items, calculate shipment valuations,
# and load structured records into PostgreSQL.
#
# Created By  : Akshaya N. A.
# Created Date: 17/12/2026
# Modified Date: 18/12/2026
# ============================================================

# PSEUDOCODE:
# 1. Import required libraries and read configuration settings.
# 2. Configure console and file logging.
# 3. Establish the PostgreSQL database connection.
# 4. Execute the SQL table creation script.
# 5. Read and parse the supplier ASN XML file.
# 6. Extract ASN metadata and flatten nested line items.
# 7. Validate quantities and unit costs.
# 8. Calculate the total value of each ASN line item.
# 9. Truncate the staging table and insert processed records.
# 10. Log the totals, release database resources and record status.

# ============================================================
# SECTION 1: IMPORT REQUIRED LIBRARIES
# ============================================================

import configparser
import logging
import xml.etree.ElementTree as ET

from pathlib import Path
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from urllib.parse import quote_plus

from sqlalchemy import create_engine, text


# ============================================================
# SECTION 2: CONFIGURATION AND LOGGING SETUP
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

CONFIG_FILE = BASE_DIR / "config" / "settings.ini"

if not CONFIG_FILE.exists():
    raise FileNotFoundError(
        f"Configuration file not found: {CONFIG_FILE}"
    )

config = configparser.ConfigParser()
config.read(CONFIG_FILE)

# Read the configured log file path.
configured_log_file = Path(config["paths"]["log_file"])

if not configured_log_file.is_absolute():
    configured_log_file = BASE_DIR / configured_log_file

# Both JSON and XML scripts use the same dated log file.
# Example: json_xml_parser_18122026.log

log_file_name = (
    f"{configured_log_file.stem}_"
    f"{datetime.now():%d%m%Y}"
    f"{configured_log_file.suffix}"
)

LOG_FILE = configured_log_file.with_name(log_file_name)

# Create the log directory if it does not exist.
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

# Configure logging to console and log file.
# Only the log message is displayed, without automatic timestamps.
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler()
    ],
    force=True
)


# ============================================================
# SECTION 3: DATABASE CONNECTION
# ============================================================

def get_database_engine():
    """
    Establish PostgreSQL database connection
    using credentials stored in settings.ini.
    """

    host = config.get("database", "host")
    port = config.get("database", "port")
    dbname = config.get("database", "dbname")
    user = config.get("database", "user")
    password = config.get("database", "password")

    # Encode special characters in credentials.
    encoded_user = quote_plus(user)
    encoded_password = quote_plus(password)

    database_url = (
        f"postgresql+psycopg2://{encoded_user}:"
        f"{encoded_password}@{host}:{port}/{dbname}"
    )

    engine = create_engine(database_url)

    # Verify database connectivity.
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    logging.info(
        "STEP 2: Database connection established successfully."
    )

    return engine


# ============================================================
# SECTION 4: SCHEMA INITIALIZATION
# ============================================================

def initialize_schema(engine):
    """
    Execute SQL initialization script to create
    the required staging tables if they do not exist.
    """

    sql_file = Path(
        config.get("paths", "sql_init_file")
    )

    if not sql_file.is_absolute():
        sql_file = BASE_DIR / sql_file

    if not sql_file.exists():
        raise FileNotFoundError(
            f"SQL initialization file not found: {sql_file}"
        )

    sql_script = sql_file.read_text(encoding="utf-8")

    # Execute SQL statements within one transaction.
    statements = [
        statement.strip()
        for statement in sql_script.split(";")
        if statement.strip()
    ]

    with engine.begin() as connection:
        for statement in statements:
            connection.exec_driver_sql(statement)

    logging.info(
        "STEP 3: Required staging tables created or verified successfully."
    )


# ============================================================
# SECTION 5: XML FILE INGESTION
# ============================================================

def parse_xml_document(xml_file):
    """
    Read and parse the supplier ASN XML document.
    """

    if not xml_file.exists():
        raise FileNotFoundError(
            f"XML input file not found: {xml_file}"
        )

    try:
        tree = ET.parse(xml_file)
        root = tree.getroot()

        logging.info(
            "STEP 4: XML input file loaded successfully."
        )

        return root

    except ET.ParseError:
        logging.exception(
            "Invalid XML document."
        )
        raise


# ============================================================
# SECTION 6: XML DATA FLATTENING AND VALIDATION
# ============================================================

def flatten_asn_data(root):
    """
    Extract ASN metadata and nested line items.

    Convert XML elements into individual relational
    database records.
    """

    records = []

    # Extract ASN-level attributes.
    asn_id = root.get("asn_id")
    supplier_name = root.get("supplier")

    if not asn_id or not supplier_name:
        raise ValueError(
            "ASN ID or supplier name is missing."
        )

    # Extract shipment header.
    shipment_header = root.find("ShipmentHeader")

    if shipment_header is None:
        raise ValueError(
            "ShipmentHeader is missing in XML."
        )

    # dispatch_date is an XML attribute.
    dispatch_date_text = shipment_header.get(
        "dispatch_date"
    )

    if not dispatch_date_text:
        raise ValueError(
            "Dispatch date is missing."
        )

    # Convert date string into Python date object.
    try:
        dispatch_date = date.fromisoformat(
            dispatch_date_text.strip()
        )

    except ValueError as error:
        raise ValueError(
            f"Invalid dispatch date: {dispatch_date_text}"
        ) from error

    # Extract nested item elements.
    items = root.findall("./Items/Item")

    if not items:
        raise ValueError(
            "No ASN line items found in XML."
        )

    for item in items:

        # Extract item-level child elements.
        drug_code = item.findtext("drug_code")
        batch_no = item.findtext("batch_no")

        shipped_vials_text = item.findtext(
            "shipped_vials"
        )

        unit_cost_text = item.findtext(
            "unit_cost_usd"
        )

        # Validate required fields.
        required_values = [
            drug_code,
            batch_no,
            shipped_vials_text,
            unit_cost_text
        ]

        if any(
            value is None or not value.strip()
            for value in required_values
        ):
            raise ValueError(
                f"Missing required information in ASN item: {item}"
            )

        # Convert data into appropriate Python types.
        try:
            shipped_vials = int(
                shipped_vials_text.strip()
            )

            unit_cost = Decimal(
                unit_cost_text.strip()
            )

        except (ValueError, InvalidOperation) as error:
            raise ValueError(
                f"Invalid quantity or unit cost in item: {item}"
            ) from error

        # Apply business validation rules.
        if shipped_vials < 0:
            raise ValueError(
                f"Negative shipped quantity for {drug_code}"
            )

        if unit_cost < 0:
            raise ValueError(
                f"Negative unit cost for {drug_code}"
            )

        # Calculate line-item valuation.
        line_total = (
            unit_cost * shipped_vials
        ).quantize(Decimal("0.01"))

        # Store flattened record.
        records.append({
            "asn_id": asn_id.strip(),
            "supplier_name": supplier_name.strip(),
            "dispatch_date": dispatch_date,
            "drug_code": drug_code.strip(),
            "batch_no": batch_no.strip(),
            "shipped_vials": shipped_vials,
            "unit_cost_usd": unit_cost,
            "line_total_usd": line_total
        })

    logging.info(
        "STEP 5: XML metadata and line items flattened successfully."
    )

    logging.info(
        "Total ASN line items extracted: %d",
        len(records)
    )

    return records


# ============================================================
# SECTION 7: TRANSACTIONAL DATABASE LOADING
# ============================================================

def load_to_database(engine, records):
    """
    Load flattened ASN records into PostgreSQL.

    Previous staging records are replaced within
    a single database transaction.
    """

    if not records:
        raise ValueError(
            "No ASN records available for database loading."
        )

    # Calculate total shipment quantity.
    total_vials = sum(
        record["shipped_vials"]
        for record in records
    )

    # Calculate total shipment valuation.
    total_valuation = sum(
        (
            record["line_total_usd"]
            for record in records
        ),
        Decimal("0.00")
    )

    # Parameterized SQL INSERT query.
    insert_query = text("""
        INSERT INTO stg_xml_supplier_asn (
            asn_id,
            supplier_name,
            dispatch_date,
            drug_code,
            batch_no,
            shipped_vials,
            unit_cost_usd,
            line_total_usd
        )
        VALUES (
            :asn_id,
            :supplier_name,
            :dispatch_date,
            :drug_code,
            :batch_no,
            :shipped_vials,
            :unit_cost_usd,
            :line_total_usd
        )
    """)

    # Execute truncate and insert within one transaction.
    with engine.begin() as connection:

        # Clear previous staging records.
        connection.execute(
            text(
                "TRUNCATE TABLE stg_xml_supplier_asn"
            )
        )

        # Insert transformed XML records.
        connection.execute(
            insert_query,
            records
        )

    # Log results only after the transaction succeeds.
    logging.info(
        "XML supplier ASN database loading completed successfully."
    )

    logging.info(
        "Total rows persisted: %d",
        len(records)
    )

    logging.info(
        "Total shipped vials: %d",
        total_vials
    )

    logging.info(
        "Total ASN shipment valuation: $%s",
        format(total_valuation, ",.2f")
    )


# ============================================================
# SECTION 8: MAIN EXECUTION
# ============================================================

def main():
    """
    Execute the complete XML ASN parsing workflow.
    """

    engine = None

    execution_start = datetime.now()
    execution_status = "FAILED"

    logging.info("=" * 60)
    logging.info("XML SUPPLIER ASN PARSER STARTED")

    logging.info(
        "Execution started at: %s",
        execution_start.strftime("%d/%m/%Y %H:%M:%S")
    )

    logging.info("=" * 60)

    try:

        # STEP 1: Read configuration.
        logging.info(
            "STEP 1: Reading configuration completed."
        )

        # STEP 2: Establish database connection.
        logging.info(
            "STEP 2: Establishing PostgreSQL connection."
        )

        engine = get_database_engine()

        # STEP 3: Initialize staging table schema.
        logging.info(
            "STEP 3: Initializing staging table schema."
        )

        initialize_schema(engine)

        # STEP 4: Read and parse XML input.
        logging.info(
            "STEP 4: Reading XML supplier ASN input."
        )

        xml_file = Path(
            config.get("paths", "xml_input_file")
        )

        if not xml_file.is_absolute():
            xml_file = BASE_DIR / xml_file

        root = parse_xml_document(xml_file)

        # STEP 5: Flatten XML line items.
        logging.info(
            "STEP 5: Flattening supplier ASN line items."
        )

        records = flatten_asn_data(root)

        # STEP 6: Prepare transformed records.
        logging.info(
            "STEP 6: Preparing supplier ASN records."
        )

        total_vials = sum(
            record["shipped_vials"]
            for record in records
        )

        total_valuation = sum(
            (
                record["line_total_usd"]
                for record in records
            ),
            Decimal("0.00")
        )

        logging.info(
            "Total ASN line items: %d",
            len(records)
        )

        logging.info(
            "Total shipped vials: %d",
            total_vials
        )

        # STEP 7: Load records into PostgreSQL.
        logging.info(
            "STEP 7: Loading records into PostgreSQL."
        )

        load_to_database(engine, records)

        # Release database resources.
        engine.dispose()
        engine = None

        logging.info(
            "Database connection resources released."
        )

        execution_status = "SUCCESS"

    except Exception:

        logging.exception(
            "XML supplier ASN pipeline execution failed."
        )

        raise

    finally:

        # Release database resources if an error occurred.
        if engine is not None:
            engine.dispose()

            logging.info(
                "Database connection resources released."
            )

        execution_end = datetime.now()

        logging.info("=" * 60)

        logging.info(
            "FINAL EXECUTION STATUS: %s",
            execution_status
        )

        logging.info(
            "XML supplier ASN parser completed at: %s",
            execution_end.strftime("%d/%m/%Y %H:%M:%S")
        )

        logging.info("=" * 60)


# ============================================================
# SECTION 9: SCRIPT ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()

# ============================================================
# END OF SCRIPT
# ============================================================
