"""
functions.py
============
Function library for the Malaysian Tax Input Program (YA 2026).

ALL user-defined functions live in this file. main.py contains no function
definitions; it holds the program logic (menus, loops, user input) and only
calls the functions below when required.

Contents (matches Task 2 in the assignment brief):
  1. Validation and authentication functions   (Task 2.1)
  2. Income tax calculation functions          (Task 2.2)
  3. Data organisation functions (list -> dict -> DataFrame)  (Task 2.3)
  4. CSV storage functions using pandas        (Task 2.4)
  5. Retrieval and display functions           (Task 2.5)
  Error handling (invalid input, missing files) is built into every section (Task 2.6).

CSV design:
  users.csv       - every registered user (User ID, IC Number); new users are appended.
  tax_records.csv - every saved calculation (user calculations AND the five test cases).
                    The 'Test Case ID' column separates them: 'N/A' = a normal user
                    calculation, 'T01'-'T05' = the tax calculation test cases.
                    The display functions show the two groups as separate tables.

Money format:
  Every money value in the record LIST, the record DICTIONARY and the DataFrame is
  stored as text with exactly 2 decimal places (e.g. "31000.00"), so printing any of
  them shows 2 decimals. Calculations are done with numbers first and formatted last.
"""
import os
import pandas as pd

# ====================================================================
# CONSTANTS AND CONFIGURATION
# ====================================================================
USERS_FILE = "users.csv"            # stores User ID and IC number
TAX_FILE = "tax_records.csv"        # stores tax calculation records
YEAR_OF_ASSESSMENT = 2026
NOT_A_TEST_CASE = "N/A"             # Test Case ID used for normal user calculations

# Column names (these become the dictionary keys and the CSV headers)
USER_COLUMNS = ["User ID", "IC Number"]
TAX_COLUMNS = ["User ID", "Test Case ID", "Year of Assessment", "Annual Income",
               "Total Tax Relief", "Chargeable Income", "Tax Before Rebate",
               "Tax Rebate", "Final Tax Payable"]
MONEY_COLUMNS = TAX_COLUMNS[3:]     # columns shown/stored as RM with 2 decimals

# YA 2026 resident individual tax bands: (upper limit of band, tax rate)
TAX_BANDS = [(5000, 0.00), (20000, 0.01), (35000, 0.03), (50000, 0.06),
             (70000, 0.11), (100000, 0.19), (400000, 0.25), (600000, 0.26),
             (2000000, 0.28), (float("inf"), 0.30)]

REBATE_AMOUNT = 400.00              # individual tax rebate
REBATE_LIMIT = 35000.00             # rebate only if chargeable income <= this


# ====================================================================
# 1. VALIDATION AND AUTHENTICATION FUNCTIONS  (Task 2.1)
# ====================================================================
def validate_user_id(user_id):
    """Return True if the User ID is 3-20 characters of letters, digits or underscore."""
    return 3 <= len(user_id) <= 20 and user_id.replace("_", "").isalnum()


def validate_ic(ic_number):
    """Return True if the IC number is exactly 12 digits."""
    return len(ic_number) == 12 and ic_number.isdigit()


def validate_amount(text):
    """Validate a money amount typed by the user (used by the input loops in main.py).
    Returns a tuple: (is_valid, value, error_message)."""
    cleaned = text.replace(",", "").replace("RM", "").replace("rm", "").strip()
    try:
        value = float(cleaned)
    except ValueError:
        return False, 0.0, "Invalid input. Please enter a number, e.g. 55000 or 55000.50."
    if value != value or value in (float("inf"), float("-inf")):
        return False, 0.0, "Invalid number."
    if value < 0:
        return False, 0.0, "Amount cannot be negative."
    return True, value, ""


def get_password_from_ic(ic_number):
    """The password is the last four digits of the IC number."""
    return ic_number[-4:]


def load_users():
    """Read users.csv into a DataFrame.
    If the file is missing, empty or corrupted, return an empty DataFrame."""
    if not os.path.exists(USERS_FILE):
        return pd.DataFrame(columns=USER_COLUMNS)
    try:
        return pd.read_csv(USERS_FILE, dtype=str)       # dtype=str keeps leading zeros in IC
    except (pd.errors.EmptyDataError, pd.errors.ParserError, OSError):
        return pd.DataFrame(columns=USER_COLUMNS)


def user_exists(user_id):
    """Return True if the User ID is already registered (case-insensitive)."""
    users = load_users()
    return user_id.lower() in users["User ID"].str.lower().tolist()


def register_user(user_id, ic_number):
    """Validate a new user and append them to users.csv (old users are kept).
    Returns a tuple: (success, message)."""
    if not validate_user_id(user_id):
        return False, "User ID must be 3-20 letters, digits or underscores."
    if not validate_ic(ic_number):
        return False, "IC number must be exactly 12 digits."
    if user_exists(user_id):
        return False, "User ID already exists."

    user_list = [user_id, ic_number]                    # information stored in a list
    user_dict = dict(zip(USER_COLUMNS, user_list))      # list converted to a dictionary
    users_df = pd.concat([load_users(), pd.DataFrame([user_dict])], ignore_index=True)
    try:
        users_df.to_csv(USERS_FILE, index=False)        # previous users are preserved
    except OSError as error:
        return False, f"Could not save user: {error}"
    return True, "Registration successful."


def authenticate_user(user_id, password):
    """Return True if the User ID is registered and the password equals
    the last 4 digits of the IC number stored in users.csv."""
    users = load_users()
    match = users[users["User ID"].str.lower() == user_id.lower()]
    if match.empty:
        return False
    return get_password_from_ic(str(match.iloc[0]["IC Number"])) == password


# ====================================================================
# 2. INCOME TAX CALCULATION FUNCTIONS  (Task 2.2)
#    These work with numbers; formatting to 2 decimals happens afterwards.
# ====================================================================
def calculate_chargeable_income(annual_income, total_relief):
    """Chargeable income = annual income - total tax relief (never below 0)."""
    return max(0.0, annual_income - total_relief)


def calculate_tax_before_rebate(chargeable_income):
    """Apply the progressive rates. Each rate is applied only to the part of
    chargeable income that falls inside its own band."""
    tax = 0.0
    lower_limit = 0.0
    for upper_limit, rate in TAX_BANDS:
        if chargeable_income > lower_limit:
            income_in_band = min(chargeable_income, upper_limit) - lower_limit
            tax += income_in_band * rate
        lower_limit = upper_limit
    return round(tax, 2)


def calculate_rebate(chargeable_income, tax_before_rebate):
    """RM400 rebate applies when chargeable income <= RM35,000.
    The rebate cannot exceed the tax (unused rebate is not refundable)."""
    if chargeable_income <= REBATE_LIMIT:
        return round(min(REBATE_AMOUNT, tax_before_rebate), 2)
    return 0.0


def calculate_tax(annual_income, total_relief):
    """Run the full calculation.
    Returns a list of numbers:
    [chargeable income, tax before rebate, tax rebate, final tax payable]."""
    chargeable = round(calculate_chargeable_income(annual_income, total_relief), 2)
    tax_before = calculate_tax_before_rebate(chargeable)
    rebate = calculate_rebate(chargeable, tax_before)
    final_tax = round(max(0.0, tax_before - rebate), 2)     # cannot be negative
    return [chargeable, tax_before, rebate, final_tax]


# ====================================================================
# 3. DATA ORGANISATION FUNCTIONS  (Task 2.3)
#    inputs + results -> list -> dictionary -> list of dictionaries -> DataFrame
#    Money values are stored with exactly 2 decimal places in all three.
# ====================================================================
def format_amount(value):
    """Return a money value as text with exactly 2 decimal places, e.g. 31000.00."""
    return f"{float(value):.2f}"


def create_record_list(user_id, annual_income, total_relief, test_case_id=NOT_A_TEST_CASE):
    """Store the inputs and calculated results in one Python list.
    The order matches TAX_COLUMNS. test_case_id is 'N/A' for normal user calculations.
    All money values in the list have 2 decimal places (e.g. '31000.00')."""
    annual_income, total_relief = float(annual_income), float(total_relief)
    results = calculate_tax(annual_income, total_relief)
    money_values = [annual_income, total_relief] + results
    money_text = [format_amount(value) for value in money_values]
    return [user_id, test_case_id, YEAR_OF_ASSESSMENT] + money_text


def record_list_to_dict(record_list):
    """Convert a record list into a dictionary using meaningful keys.
    The money values keep their 2 decimal places."""
    return dict(zip(TAX_COLUMNS, record_list))


def records_to_dataframe(record_dicts):
    """Convert a list of record dictionaries into a pandas DataFrame.
    The money columns keep their 2 decimal places."""
    return pd.DataFrame(record_dicts, columns=TAX_COLUMNS)


def split_records(records_df):
    """Split a records DataFrame into two separate tables.
    Returns (user_calculations_df, test_cases_df) using the Test Case ID column."""
    is_user_row = records_df["Test Case ID"].astype(str) == NOT_A_TEST_CASE
    return records_df[is_user_row], records_df[~is_user_row]


# ====================================================================
# 4. CSV STORAGE FUNCTIONS USING PANDAS  (Task 2.4)
# ====================================================================
def save_tax_records(new_df):
    """Append a DataFrame to tax_records.csv while preserving previously saved
    records. Money values are written with 2 decimals. Returns True if saved."""
    try:
        if os.path.exists(TAX_FILE) and os.path.getsize(TAX_FILE) > 0:
            old_df = pd.read_csv(TAX_FILE, keep_default_na=False)
            for column in MONEY_COLUMNS:
                old_df[column] = old_df[column].map(format_amount)
            new_df = pd.concat([old_df, new_df], ignore_index=True)
        new_df.to_csv(TAX_FILE, index=False)
        return True
    except (OSError, pd.errors.ParserError, KeyError, ValueError) as error:
        print(f"Error saving records: {error}")
        return False


# ====================================================================
# 5. RETRIEVAL AND DISPLAY FUNCTIONS  (Task 2.5)
# ====================================================================
def load_tax_records(user_id=None):
    """Read tax_records.csv with pd.read_csv into a DataFrame. If user_id is given,
    return only that user's rows. Money columns are returned with 2 decimal places.
    A missing/empty/corrupted file gives an empty DataFrame."""
    if not os.path.exists(TAX_FILE):
        print("tax_records.csv not found yet. No records saved.")
        return pd.DataFrame(columns=TAX_COLUMNS)
    try:
        records_df = pd.read_csv(TAX_FILE, keep_default_na=False)
        for column in MONEY_COLUMNS:
            records_df[column] = records_df[column].map(format_amount)
    except (pd.errors.EmptyDataError, pd.errors.ParserError, OSError, KeyError, ValueError):
        print("tax_records.csv is empty or unreadable.")
        return pd.DataFrame(columns=TAX_COLUMNS)
    if user_id is not None:
        records_df = records_df[records_df["User ID"].str.lower() == user_id.lower()]
    return records_df


def saved_test_cases(user_id):
    """Return the set of Test Case IDs already saved for this user
    (prevents the five test cases being saved twice)."""
    records_df = load_tax_records(user_id)
    return set(records_df["Test Case ID"].astype(str)) if not records_df.empty else set()


def format_money(value):
    """Format a money value as RM with two decimal places."""
    return f"RM {float(value):,.2f}"


def display_result(record_dict):
    """Print one tax calculation (a record dictionary) clearly, in RM."""
    print(f"\n----- Tax Calculation Result (YA {record_dict['Year of Assessment']}) -----")
    for key in MONEY_COLUMNS:
        print(f"{key:<20}: {format_money(record_dict[key]):>18}")
    print("-" * 46)


def display_records(records_df):
    """Print a DataFrame of records (money columns already have 2 decimals)."""
    if records_df.empty:
        print("No records to display.")
        return
    print(records_df.to_string(index=False))


def display_record_tables(records_df):
    """Show saved records as two separate tables:
    1) user calculations, 2) the five tax calculation test cases."""
    user_df, test_df = split_records(records_df)
    print("\n[Table 1] User tax calculations")
    display_records(user_df)
    print("\n[Table 2] Tax calculation test cases (T01-T05)")
    display_records(test_df)