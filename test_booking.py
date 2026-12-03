
import csv
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException


# ==========================================
# CSV FILE SELECTION AND VALIDATION
# ==========================================

root = tk.Tk()
root.withdraw()

csv_path = filedialog.askopenfilename(
    title="Select your services CSV file",
    filetypes=[
        ("All files", "*.*"),
        ("CSV files", "*.csv")
    ]
)

if not csv_path:
    messagebox.showinfo(
        "Cancelled",
        "No CSV file selected. Program will close."
    )
    root.destroy()
    raise SystemExit

try:
    with open(csv_path, newline="", encoding="utf-8-sig") as file:
        services = list(csv.DictReader(file))

    if not services:
        raise ValueError("The selected CSV file is empty.")

    if "service" not in services[0]:
        raise ValueError(
            "The CSV file must contain a column named 'service'."
        )

except Exception as e:
    messagebox.showerror("CSV Error", str(e))
    root.destroy()
    raise SystemExit

root.destroy()


# ==========================================
# WEBSITE ELEMENT LOCATORS
# ==========================================

SERVICE = (By.CSS_SELECTOR, 'input[placeholder="Select Service"]')

SEARCH = (
    By.XPATH,
    '//a[normalize-space()="Show Available Times"]'
)

ERROR = (By.ID, "serviceRequiredError")

RESULTS = (
    By.XPATH,
    '//h2[normalize-space()="When Should Your Appointment Start?"]'
)

TIMES = (
    By.CSS_SELECTOR,
    'a[onclick*="AvailableTimeSelected_TimeStep"]'
)


# ==========================================
# OPEN BOOKING WEBSITE
# ==========================================

def open_booking():
    driver = webdriver.Chrome()

    # EXPLICIT WAIT:
    # Waits up to 40 seconds for website elements and conditions.
    wait = WebDriverWait(
        driver,
        40,
        ignored_exceptions=(StaleElementReferenceException,)
    )

    try:
        driver.get("https://www.salonsibelle.ca/")

        old_tabs = set(driver.window_handles)

        # EXPLICIT WAIT:
        # Waits until the Book Online link becomes clickable.
        wait.until(
            EC.element_to_be_clickable(
                (By.LINK_TEXT, "Book Online")
            )
        ).click()

        # EXPLICIT WAIT:
        # Waits until the booking page opens in a new tab
        # or the current tab navigates to the booking website.
        wait.until(
            lambda d: bool(set(d.window_handles) - old_tabs)
            or "mysalononline.com" in d.current_url
        )

        new_tabs = set(driver.window_handles) - old_tabs

        if new_tabs:
            driver.switch_to.window(next(iter(new_tabs)))

        # EXPLICIT WAIT:
        # Waits until the service input becomes visible.
        wait.until(EC.visibility_of_element_located(SERVICE))

        # EXPLICIT WAIT:
        # Waits until the service field is empty and ready.
        wait.until(
            lambda d: d.find_element(*SERVICE).get_attribute("value") == ""
        )

        return driver, wait

    except Exception:
        driver.quit()
        raise


# ==========================================
# SELECT A SERVICE
# ==========================================

def select_service(driver, wait, name):

    # EXPLICIT WAIT:
    # Waits until the service input is clickable.
    field = wait.until(EC.element_to_be_clickable(SERVICE))

    field.clear()
    field.send_keys(name)

    # EXPLICIT WAIT:
    # Waits until the exact matching service option appears.
    def click_option(browser):
        for option in browser.find_elements(By.CSS_SELECTOR, "li"):
            if option.is_displayed() and option.text.strip() == name:
                option.click()
                return True
        return False

    wait.until(click_option)

    # EXPLICIT WAIT:
    # Waits until the input contains the selected service name.
    wait.until(
        lambda d: d.find_element(*SERVICE).get_attribute("value") == name
    )


# ==========================================
# NEGATIVE TEST: EMPTY SERVICE VALIDATION
# ==========================================

def check_empty_service(driver, wait):

    # ASSERTION 1:
    # Verifies that the service input is empty before searching.
    assert driver.find_element(*SERVICE).get_attribute("value") == ""

    # EXPLICIT WAIT:
    # Waits until the search button becomes clickable.
    wait.until(
        EC.element_to_be_clickable(SEARCH)
    ).click()

    # EXPLICIT WAIT:
    # Waits until the validation error becomes visible.
    error = wait.until(EC.visibility_of_element_located(ERROR))

    # ASSERTION 2:
    # Verifies that the website displays the expected error message.
    assert error.text.strip() == "Select a service"


# ==========================================
# MAIN TEST EXECUTION
# ==========================================

for flow in [1, 2]:

    for row in services:

        driver, wait = open_booking()

        try:
            # FLOW 2:
            # Tests empty-service validation before selecting a service.
            if flow == 2:
                check_empty_service(driver, wait)

            name = row["service"]

            select_service(driver, wait, name)

            # ADDITIONAL ASSERTION:
            # Verifies that the correct service was selected.
            assert (
                driver.find_element(*SERVICE).get_attribute("value") == name
            )

            # EXPLICIT WAIT:
            # Waits until the search button becomes clickable.
            wait.until(EC.element_to_be_clickable(SEARCH)).click()

            # EXPLICIT WAIT:
            # Waits until the appointment results heading appears.
            assert wait.until(
                EC.visibility_of_element_located(RESULTS)
            ).is_displayed()

            # EXPLICIT WAIT:
            # Waits until at least one visible appointment time is found.
            times = wait.until(
                lambda d: [
                    item.text.strip()
                    for item in d.find_elements(*TIMES)
                    if item.is_displayed() and item.text.strip()
                ]
            )

            # ASSERTION 3:
            # Verifies that the website returned at least one appointment time.
            assert len(times) > 0

        finally:
            driver.quit()

    # FLOW 1:
    # Tests empty-service validation after testing all valid services.
    if flow == 1:

        driver, wait = open_booking()

        try:
            check_empty_service(driver, wait)

        finally:
            driver.quit()

