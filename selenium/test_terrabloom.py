import json, os, time, urllib.request
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = os.getenv("TERRABLOOM_URL", "http://127.0.0.1").rstrip("/")
SCREENSHOT = os.getenv("SELENIUM_SCREENSHOT", "selenium-terrabloom.png")
options = Options()
for arg in ["--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", "--window-size=1600,1200"]:
    options.add_argument(arg)
driver = webdriver.Chrome(options=options)
zone_name = f"Selenium Zone {int(time.time())}"
try:
    driver.get(BASE_URL)
    WebDriverWait(driver, 20).until(EC.title_contains("TerraBloom"))
    print("PASS: Homepage title is TerraBloom Greenhouse Control")
    WebDriverWait(driver, 20).until(lambda d: "All three tiers connected" in d.find_element(By.ID, "health").text)
    print("PASS: Backend status displayed: All three tiers connected")
    WebDriverWait(driver, 20).until(lambda d: d.find_element(By.ID, "total").text.isdigit())
    print(f"PASS: Zone statistics loaded, total zones = {driver.find_element(By.ID, 'total').text}")
    driver.find_element(By.NAME, "name").send_keys(zone_name)
    driver.find_element(By.NAME, "crop").send_keys("Selenium Lettuce")
    driver.find_element(By.NAME, "location").send_keys("Test Wing")
    driver.find_element(By.NAME, "grower").send_keys("Selenium Tester")
    moisture = driver.find_element(By.NAME, "moisture"); moisture.clear(); moisture.send_keys("42")
    Select(driver.find_element(By.NAME, "priority")).select_by_visible_text("High")
    driver.find_element(By.CSS_SELECTOR, "#zoneForm button").click()
    WebDriverWait(driver, 20).until(lambda d: zone_name in d.find_element(By.ID, "zoneGrid").text)
    print("PASS: Zone created and displayed")
    driver.save_screenshot(SCREENSHOT)
    print(f"PASS: Screenshot saved to {SCREENSHOT}")
finally:
    driver.quit()

with urllib.request.urlopen(f"{BASE_URL}/api/zones", timeout=10) as response:
    payload = json.load(response)
zones = payload.get("zones", []) if isinstance(payload, dict) else payload
for zone in zones:
    if zone.get("name") == zone_name:
        req = urllib.request.Request(f"{BASE_URL}/api/zones/{zone['id']}", method="DELETE")
        urllib.request.urlopen(req, timeout=10).read()
        print("PASS: Selenium test zone cleaned up through the API")
        break
print("SELENIUM TEST PASSED")
