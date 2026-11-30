import functions as fn

# Five tax calculation test cases: [Test Case ID, Annual Income, Total Tax Relief]
TEST_CASES = [
    ["T01", 9000, 9000],
    ["T02", 40000, 9000],
    ["T03", 65000, 14000],
    ["T04", 120000, 18000],
    ["T05", 83000, 12000],
]

# ====================================================================
# 1. START MENU (loops until the user chooses Exit)
# ====================================================================
program_running = True
while program_running:
    print("\n=== Malaysian Tax Input Program (YA 2026) ===")
    print("1. Register (new user)")
    print("2. Login (registered user)")
    print("3. Exit")
    start_choice = input("Choose an option (1-3): ").strip()

    # ----------------------------------------------------------------
    # 1a. REGISTRATION: new user enters a User ID and a 12-digit IC
    # ----------------------------------------------------------------
    if start_choice == "1":
        print("\n--- Register New User ---")
        cancelled = False

        # Loop until a valid and unused User ID is entered (0 cancels)
        while True:
            new_user_id = input("Choose a User ID (or 0 to cancel): ").strip()
            if new_user_id == "0":
                cancelled = True
                break
            if not fn.validate_user_id(new_user_id):
                print("  User ID must be 3-20 letters, digits or underscores.")
            elif fn.user_exists(new_user_id):
                print("  User ID already taken.")
            else:
                break

        # Loop until a valid 12-digit IC number is entered (0 cancels)
        if not cancelled:
            while True:
                new_ic = input("Enter 12-digit IC number, no dashes (or 0 to cancel): ").strip()
                if new_ic == "0":
                    cancelled = True
                    break
                if fn.validate_ic(new_ic):
                    break
                print("  IC number must be exactly 12 digits.")

        # Save the new user to users.csv (existing users are preserved)
        if not cancelled:
            success, message = fn.register_user(new_user_id, new_ic)
            print(message)
            if success:
                print("Your password is the last 4 digits of your IC number.")

    # ----------------------------------------------------------------
    # 1b. LOGIN: registered user, 3 attempts (password = last 4 IC digits)
    # ----------------------------------------------------------------
    elif start_choice == "2":
        print("\n--- Login ---")
        logged_in_user = None
        login_id = input("User ID: ").strip()
        attempts_left = 3
        while attempts_left > 0:
            password = input("Password (last 4 digits of IC): ").strip()
            if fn.authenticate_user(login_id, password):
                logged_in_user = login_id
                print(f"Login successful. Welcome, {logged_in_user}!")
                break
            attempts_left -= 1
            print(f"Incorrect User ID or password. Attempts left: {attempts_left}")

        if logged_in_user is None:
            print("Too many failed attempts. Returning to main menu.")

        # ============================================================
        # 2. TAX MENU - only reachable after successful authentication
        # ============================================================
        while logged_in_user is not None:
            print(f"\n===== Tax Menu (user: {logged_in_user}) =====")
            print("1. Calculate tax")
            print("2. View my saved records")
            print("3. View all saved records")
            print("4. Run and save the five test cases")
            print("5. Logout")
            tax_choice = input("Choose an option (1-5): ").strip()

            # --------------------------------------------------------
            # 2a. CALCULATE TAX FOR THE USER'S OWN INCOME
            # --------------------------------------------------------
            if tax_choice == "1":
                print("\n--- Tax Calculation (YA 2026) ---")

                # Task 1.3: input annual income and total tax relief (validated in loops)
                prompts = ["Annual income (RM): ",
                           "Total tax relief (RM, include RM9,000 individual relief): "]
                amounts = []
                for prompt in prompts:
                    while True:
                        is_valid, value, message = fn.validate_amount(input(prompt))
                        if is_valid:
                            amounts.append(value)
                            break
                        print("  " + message)
                annual_income, total_relief = amounts

                # Tasks 1.4 + 1.6: calculate and store inputs + results in a LIST
                record_list = fn.create_record_list(logged_in_user, annual_income, total_relief)
                # Task 1.6: convert the list into a DICTIONARY with meaningful keys
                record_dict = fn.record_list_to_dict(record_list)
                # Task 1.5: present the result clearly
                fn.display_result(record_dict)

                # Task 1.8: ask whether to save (loop until y or n)
                while True:
                    save_choice = input("Save this record to tax_records.csv? (y/n): ").strip().lower()
                    if save_choice in ("y", "n"):
                        break
                    print("  Please enter y or n.")

                if save_choice == "y":
                    # Task 1.7: list of dictionaries -> pandas DataFrame, then save to CSV
                    record_df = fn.records_to_dataframe([record_dict])
                    if fn.save_tax_records(record_df):
                        print("Record saved.")
                    else:
                        print("Record could not be saved.")

            # --------------------------------------------------------
            # 2b / 2c. RETRIEVE AND DISPLAY SAVED RECORDS (Task 1.8)
            #          shown as two tables: user calculations and test cases
            # --------------------------------------------------------
            elif tax_choice == "2":
                print("\n--- My Saved Tax Records ---")
                fn.display_record_tables(fn.load_tax_records(logged_in_user))

            elif tax_choice == "3":
                print("\n--- All Saved Tax Records ---")
                fn.display_record_tables(fn.load_tax_records())

            # --------------------------------------------------------
            # 2d. FIVE TAX CALCULATION TEST CASES
            #     lists -> dictionaries -> DataFrame -> CSV -> retrieve
            # --------------------------------------------------------
            elif tax_choice == "4":
                print("\n--- Tax Calculation Test Cases ---")

                # Step 1: each test case is calculated and stored as a LIST
                record_lists = []
                for case_id, case_income, case_relief in TEST_CASES:
                    record_lists.append(
                        fn.create_record_list(logged_in_user, case_income, case_relief, case_id))
                print("\nStep 1: Records as Python lists")
                for record_list in record_lists:
                    print(record_list)

                # Step 2: each list is converted to a DICTIONARY
                record_dicts = []
                for record_list in record_lists:
                    record_dicts.append(fn.record_list_to_dict(record_list))
                print("\nStep 2: Records as dictionaries")
                for record_dict in record_dicts:
                    print(record_dict)

                # Step 3: the list of dictionaries is converted to a pandas DATAFRAME
                test_df = fn.records_to_dataframe(record_dicts)
                print("\nStep 3: Records as a pandas DataFrame")
                print(test_df.to_string(index=False))

                # Step 4: save to tax_records.csv, skipping test cases already saved
                already_saved = fn.saved_test_cases(logged_in_user)
                new_df = test_df[~test_df["Test Case ID"].isin(already_saved)]
                if new_df.empty:
                    print("\nStep 4: Test cases already saved (no duplicates added).")
                elif fn.save_tax_records(new_df):
                    print(f"\nStep 4: {len(new_df)} test case(s) saved to tax_records.csv.")

                # Step 5: retrieve from the CSV with pandas; show ONLY the test cases
                # as their own separate table
                print("\nStep 5: Test case output retrieved from tax_records.csv")
                stored_df = fn.load_tax_records(logged_in_user)
                user_part_df, test_part_df = fn.split_records(stored_df)
                fn.display_records(test_part_df)

            # --------------------------------------------------------
            # 2e. LOGOUT (returns to the start menu)
            # --------------------------------------------------------
            elif tax_choice == "5":
                print("Logged out.")
                logged_in_user = None

            else:
                print("Invalid choice. Please enter 1-5.")

    # ----------------------------------------------------------------
    # 1c. EXIT
    # ----------------------------------------------------------------
    elif start_choice == "3":
        print("Goodbye!")
        program_running = False

    else:
        print("Invalid choice. Please enter 1-3.")

