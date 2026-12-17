
# ============================================================
# BATCH 16 - PYTHON TASK 4
#
# Script Name : parse_json_telemetry.py
# Objective   : To process cold-chain shipment sensor readings,
#               identify temperature excursions and store the
#               structured telemetry records in PostgreSQL.
#
# Created By  : Akshaya N. A.
# Created Date: 17/12/2026
# Modified Date: 18/12/2026
# ============================================================

# PSEUDOCODE:
# 1. Import required libraries and load configuration settings.
# 2. Configure console and file logging.
# 3. Establish the PostgreSQL database connection.
# 4. Read and execute the SQL table creation script.
# 5. Load and parse the JSON telemetry input file.
# 6. Extract shipment details and flatten nested sensor readings.
# 7. Evaluate temperature compliance for every reading.
# 8. Truncate the staging table and insert all processed records.
# 9. Log the total records loaded and temperature excursions.
# 10. Release database resources and record execution status.

# ============================================================
# SECTION 1: IMPORT REQUIRED LIBRARIES
# ============================================================

import json
import logging
import configparser

from pathlib import Path
from datetime import datetime

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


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

# Read input and SQL file paths.
json_input_file = Path(config["paths"]["json_input_file"])
sql_file = Path(config["paths"]["sql_init_file"])

if not json_input_file.is_absolute():
    json_input_file = BASE_DIR / json_input_file

if not sql_file.is_absolute():
    sql_file = BASE_DIR / sql_file

# Read temperature compliance boundaries.
min_safe_temp_c = config.getfloat(
    "compliance", "min_safe_temp_c"
)

max_safe_temp_c = config.getfloat(
    "compliance", "max_safe_temp_c"
)

# Both JSON and XML scripts use the same dated log file.
# Example: json_xml_parser_18122026.log

configured_log_file = Path(config["paths"]["log_file"])

if not configured_log_file.is_absolute():
    configured_log_file = BASE_DIR / configured_log_file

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

logger = logging.getLogger(__name__)


# ============================================================
# SECTION 3: DATABASE CONNECTION
# ============================================================

def create_database_engine():
    """Establish a PostgreSQL database connection."""

    db_url = URL.create(
        drivername="postgresql+psycopg2",
        username=config["database"]["user"],
        password=config["database"]["password"],
        host=config["database"]["host"],
        port=config.getint("database", "port"),
        database=config["database"]["dbname"]
    )

    engine = create_engine(db_url)

    # Verify database connection.
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))

    logger.info(
        "STEP 2: Database connection established successfully."
    )

    return engine


# ============================================================
# SECTION 4: SCHEMA INITIALIZATION
# ============================================================

def initialize_schema(engine):
    """Execute the SQL file to create required staging tables."""

    if not sql_file.exists():
        raise FileNotFoundError(
            f"SQL schema file not found: {sql_file}"
        )

    sql_script = sql_file.read_text(encoding="utf-8")

    # Execute SQL statements using an active SQLAlchemy connection.
    statements = [
        statement.strip()
        for statement in sql_script.split(";")
        if statement.strip()
    ]

    with engine.begin() as conn:
        for statement in statements:
            conn.exec_driver_sql(statement)

    logger.info(
        "STEP 3: Required staging tables created or verified successfully."
    )


# ============================================================
# SECTION 5: JSON FILE INGESTION
# ============================================================

def load_json_file():
    """Read and parse the JSON telemetry file."""

    if not json_input_file.exists():
        raise FileNotFoundError(
            f"JSON input file not found: {json_input_file}"
        )

    try:
        with json_input_file.open("r", encoding="utf-8") as file:
            data = json.load(file)

    except json.JSONDecodeError as err:
        logger.error("Malformed JSON input file: %s", err)
        return None

    if not isinstance(data, list):
        raise ValueError(
            "JSON input must contain a list of shipment objects."
        )

    logger.info(
        "STEP 4: JSON input file loaded successfully. "
        "Shipment records: %d",
        len(data)
    )

    return data


# ============================================================
# SECTION 6: FLATTENING AND TEMPERATURE VALIDATION
# ============================================================

def process_telemetry(shipments):
    """Flatten nested JSON readings and evaluate compliance."""

    processed_records = []
    excursion_count = 0

    for item in shipments:

        # Extract shipment-level metadata safely.
        shipment_id = item.get("shipment_id", "")

        carrier_name = (
            (item.get("carrier") or {}).get("name", "UNKNOWN")
        )

        origin_hub = item.get("origin_hub", "UNKNOWN")

        destination_site = item.get(
            "destination_site", "UNKNOWN"
        )

        # Read nested sensor readings.
        readings = item.get("readings") or []

        for reading in readings:

            sensor_timestamp = reading.get(
                "sensor_timestamp",
                reading.get("timestamp")
            )

            temp_celsius = float(
                reading["temp_celsius"]
            )

            # Check temperature against configured boundaries.
            if (
                temp_celsius < min_safe_temp_c
                or temp_celsius > max_safe_temp_c
            ):
                compliance_status = "EXCURSION_BREACH"
                excursion_count += 1

            else:
                compliance_status = "SAFE"

            # Convert timestamp string into Python datetime.
            if isinstance(sensor_timestamp, str):
                sensor_timestamp = datetime.fromisoformat(
                    sensor_timestamp
                )

            # Create one relational record per sensor reading.
            processed_records.append({
                "shipment_id": shipment_id,
                "carrier_name": carrier_name,
                "origin_hub": origin_hub,
                "destination_site": destination_site,
                "sensor_timestamp": sensor_timestamp,
                "temp_celsius": temp_celsius,
                "compliance_status": compliance_status
            })

    logger.info(
        "STEP 5: JSON shipment metadata and sensor readings "
        "flattened successfully."
    )

    logger.info(
        "STEP 6: Temperature compliance evaluation completed."
    )

    return processed_records, excursion_count


# ============================================================
# SECTION 7: TRANSACTIONAL DATABASE LOADING
# ============================================================

def load_telemetry_to_database(engine, records):
    """Replace existing staging records with the latest data."""

    insert_query = text("""
        INSERT INTO stg_json_cold_chain (
            shipment_id,
            carrier_name,
            origin_hub,
            destination_site,
            sensor_timestamp,
            temp_celsius,
            compliance_status
        )
        VALUES (
            :shipment_id,
            :carrier_name,
            :origin_hub,
            :destination_site,
            :sensor_timestamp,
            :temp_celsius,
            :compliance_status
        )
    """)

    # Atomic transaction: truncate and insert together.
    with engine.begin() as conn:

        conn.execute(
            text("TRUNCATE TABLE stg_json_cold_chain")
        )

        if records:
            conn.execute(insert_query, records)

    logger.info(
        "JSON telemetry database loading completed successfully."
    )

    logger.info(
        "Total rows persisted: %d | Temperature excursions: %d",
        len(records),
        sum(
            1 for record in records
            if record["compliance_status"] == "EXCURSION_BREACH"
        )
    )


# ============================================================
# SECTION 8: MAIN EXECUTION
# ============================================================

def main():
    """Execute the complete JSON telemetry processing workflow."""

    start_time = datetime.now()
    engine = None
    execution_status = "FAILED"

    logger.info("=" * 60)
    logger.info("JSON COLD-CHAIN TELEMETRY PARSER STARTED")
    logger.info(
        "Execution started at: %s",
        start_time.strftime("%d/%m/%Y %H:%M:%S")
    )
    logger.info("=" * 60)

    try:

        logger.info("STEP 1: Reading configuration completed.")

        logger.info("STEP 2: Establishing PostgreSQL connection.")
        engine = create_database_engine()

        logger.info("STEP 3: Initializing staging table schema.")
        initialize_schema(engine)

        logger.info("STEP 4: Reading JSON telemetry input.")
        shipments = load_json_file()

        if shipments is None:
            raise ValueError(
                "JSON parsing failed. No database records loaded."
            )

        logger.info("STEP 5: Flattening shipment sensor readings.")
        records, excursion_count = process_telemetry(shipments)

        logger.info("STEP 6: Preparing temperature compliance results.")
        logger.info("Total flattened readings: %d", len(records))
        logger.info("Total excursions detected: %d", excursion_count)

        # Verify expected output for the supplied task dataset.
        if len(records) != 4 or excursion_count != 2:
            raise ValueError(
                "JSON output verification failed. "
                "Expected 4 records and 2 excursions."
            )

        logger.info("STEP 7: Loading records into PostgreSQL.")
        load_telemetry_to_database(engine, records)

        execution_status = "SUCCESS"

    except Exception:
        logger.exception(
            "JSON telemetry pipeline execution failed."
        )
        raise

    finally:

        if engine is not None:
            engine.dispose()
            logger.info(
                "Database connection resources released."
            )

        end_time = datetime.now()

        logger.info("=" * 60)
        logger.info(
            "FINAL EXECUTION STATUS: %s",
            execution_status
        )
        logger.info(
            "JSON telemetry parser completed at: %s",
            end_time.strftime("%d/%m/%Y %H:%M:%S")
        )
        logger.info("=" * 60)


# ============================================================
# SECTION 9: SCRIPT ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()

# ============================================================
# END OF SCRIPT
# ============================================================
