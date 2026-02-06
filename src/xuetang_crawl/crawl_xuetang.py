import pandas as pd
import numpy as np
import time
import random
import json

import requests
import selenium
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import NoSuchElementException
from selenium.common.exceptions import StaleElementReferenceException
from selenium.common.exceptions import ElementClickInterceptedException


def random_delay(min_sec=2, max_sec=5):
    '''Gọi random_delay sau mỗi trang scrape'''
    time.sleep(random.uniform(min_sec, max_sec))
    
def Create_WebDriver ():  
    """Khởi tạo WebDriver với cấu hình tùy chỉnh"""  
    options = Options()
    # Bỏ comment nếu muốn chạy headless (ẩn trình duyệt)
    # options.add_argument('--headless')

    # Các option giúp chạy ổn định trên macOS
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')

    # Giúp ẩn dấu hiệu tự động hóa
    options.add_argument('--disable-blink-features=AutomationControlled')

    # Tắt popup, extension
    options.add_argument('--disable-extensions')
    options.add_argument('--disable-popup-blocking')

    # Giả lập user-agent trình duyệt thật
    options.add_argument(
        "user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
    )

    # Tắt GPU cho máy không dùng đồ họa hoặc headless
    options.add_argument('--disable-gpu')

    # Cỡ cửa sổ trình duyệt
    options.add_argument('--window-size=1920,1080')

    driver = webdriver.Chrome(options=options)

    # Ẩn navigator.webdriver giúp tránh bị phát hiện bot
    driver.execute_cdp_cmd(
        'Page.addScriptToEvaluateOnNewDocument',
        {
            'source': '''
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined})
            '''
        }
    )

    # Ví dụ random delay mô phỏng người dùng
    time.sleep(random.uniform(2,5))
    return driver

JSON_FILE = "course_time2.json"

def load_progress(json_file):
    """Load dữ liệu đã crawl để tránh crawl lại."""
    try:
        with open(json_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []


def save_progress(json_file, data):
    """Append vào JSON mỗi lần crawl xong 1 khóa học."""
    old = load_progress(json_file)
    old.append(data)
    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(old, f, ensure_ascii=False, indent=4)


def scroll_dropdown(driver):
    """Scroll dropdown Element-UI và trigger event scroll để Vue re-render."""
    wrap = driver.find_element(By.XPATH, "//div[contains(@class, 'el-scrollbar__wrap')]")

    driver.execute_script("""
        arguments[0].scrollTop = arguments[0].scrollHeight;
        arguments[0].dispatchEvent(new Event('scroll'));
    """, wrap)
    # ⚡ ép UI re-render bằng cách "blur" dropdown 1ms (Vue thường cần trigger)
    driver.execute_script("arguments[0].dispatchEvent(new Event('scroll'))", wrap)
    time.sleep(0.8)  # cho Vue time để render item mới


def extract_start_end(driver):
    """Lấy Start-End time, xử lý text"""
    p = driver.find_element(By.XPATH, "//p[contains(@class,'kksj')]")
    return p.text.strip()

def click_last_dropdown_item(driver):
    item_2019 = WebDriverWait(driver, 10).until(
    EC.visibility_of_element_located(
            (By.XPATH, '//li[contains(@class, "el-select-dropdown__item") and contains(text(), "2019")]')
        )
    )
    click_2019 = WebDriverWait(driver, 10).until(
    EC.element_to_be_clickable(
            (By.XPATH, '//li[contains(@class, "el-select-dropdown__item") and contains(text(), "2019")]')
        )
    )
    click_2019.click()

def scroll_until_item_appears(driver, target_text="2019", max_scroll=30):
    wrap = driver.find_element(By.XPATH, "//div[contains(@class, 'el-scrollbar__wrap')]")
    
    for i in range(max_scroll):
        # thử tìm item
        try:
            item = driver.find_element(
                By.XPATH, f'//li[contains(@class,"el-select-dropdown__item") and contains(text(), "{target_text}")]'
            )
            if item.is_displayed():
                return item
        except:
            pass

        # scroll thêm
        driver.execute_script("arguments[0].scrollTop += 120;", wrap)
        driver.execute_script("arguments[0].dispatchEvent(new Event('scroll'))", wrap)
        time.sleep(0.25)

    return None

# def reliable_click_item(driver, text="2019"):
#     item = scroll_until_item_appears(driver, text)

#     if not item:
#         print(" ❌ Không tìm thấy item sau khi scroll hết cỡ")
#         return False

#     # đợi clickable
#     clickable = WebDriverWait(driver, 10).until(
#         EC.element_to_be_clickable(
#             (By.XPATH, f'//li[contains(@class,"el-select-dropdown__item") and contains(text(), "{text}")]')
#         )
#     )
#     clickable.click()
#     return True

def reliable_click_item(driver, text="2019"):
    """Click item - debug version để xem tất cả items"""
    wrap = driver.find_element(By.XPATH, "//div[contains(@class, 'el-scrollbar__wrap')]")
    
    # 1️⃣ Scroll xuống cuối
    driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight;", wrap)
    time.sleep(1.5)
    
    # 2️⃣ Debug: In tất cả items
    all_items = driver.find_elements(By.XPATH, '//li[contains(@class,"el-select-dropdown__item")]')
    print(f"   [DEBUG] Tổng items: {len(all_items)}")
    if all_items:
        for i, item in enumerate(all_items[-3:]):
            print(f"   [DEBUG] Item {i}: '{item.text}'")
    
    # 3️⃣ Tìm item chứa "2019"
    try:
        items_with_2019 = driver.find_elements(By.XPATH, f'//li[contains(@class,"el-select-dropdown__item") and contains(text(), "{text}")]')
        if not items_with_2019:
            print(f"   [DEBUG] Không tìm item chứa '{text}'")
            if all_items:
                driver.execute_script("arguments[0].click();", all_items[-1])
                time.sleep(1)
                return True
            return False
        
        item = items_with_2019[-1]
        driver.execute_script("arguments[0].click();", item)
        time.sleep(1)
        
        try:
            WebDriverWait(driver, 2).until(
                EC.invisibility_of_element_located(
                    (By.XPATH, "//div[contains(@class, 'el-scrollbar__wrap')]")
                )
            )
            print(f"✅ Click '{text}' thành công!")
            return True
        except:
            return False
    except Exception as e:
        print(f"❌ Lỗi: {str(e)}")
        return False

def crawl_course(driver, name):
    """Crawl 1 khóa học — thử tối đa 3 lần"""

    print(f"\n :> Crawl khóa: {name}")

    # 1. Tìm khóa học
    driver.get(
        f"https://www.xuetangx.com/search?query={name}&page=1&ss=manual_search&channel=i.area.manual_search"
    )
    time.sleep(4)

    try:
        # Tìm phần tử kết quả đầu tiên - có thể là nhiều selector khác nhau
        first_course = None
        try:
            first_course = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, '//div[@class="resultListCon"]'))
            )
        except:
            # Thử selector khác
            try:
                first_course = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, '//div[contains(@class,"resultListCon")]'))
                )
            except:
                # Nếu vẫn không tìm thấy, bỏ qua
                print(f"    ❌ Không tìm thấy kết quả tìm kiếm cho '{name}'")
                return None
        
        first_course.click()
        time.sleep(3)

        # 2. Mở dropdown thời gian
        time_list = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable(
                (By.XPATH, '//div[contains(@class, "el-input--suffix")]')
            )
        )
        time_list.click()
        time.sleep(1)

        # 3. Scroll xuống cuối (để xuất hiện năm 2019)
        success = reliable_click_item(driver, "2019")
        if not success:
            print("    ❌ Không click được 2019")
            return None
        
        # 5. Extract thời gian
        time_data = extract_start_end(driver)

        print(f"   ✅ Lấy thời gian thành công: {time_data}")

        return time_data  # thành công → trả về
    
    except Exception as e:
        print(f"    ❌ Lỗi: {str(e)}")
        return None

# -----------------------------------------------------------------------

if __name__ == "__main__":
    df = pd.read_csv("/Users/kittnguyen/Documents/MOOCCubeX/data/Courses_Preprocessing.csv").drop(columns="Unnamed: 0")
    course_time = pd.read_json('/Users/kittnguyen/Documents/MOOCCubeX/src/xuetang_crawl/course_time.json')
    final_df = pd.merge(df, course_time,on="name",how="left")
    df_null = final_df[final_df["time"].isnull()]
    course_names = df_null["name"].unique().tolist()
    driver = Create_WebDriver()

    # Load những khóa đã crawl
    done = load_progress(JSON_FILE)
    done_names = {item["name"] for item in done}

    for name in course_names:
        try:
            if name in done_names:
                print(f" ⏭️ Bỏ qua (đã crawl): {name}")
                continue

            time_data = crawl_course(driver, name)

            if time_data:
                save_progress(JSON_FILE, {"name": name, "time": time_data})
                print(f" Đã lưu: {name}")
            else:
                print(f" ⏭️ BỎ QUA khóa không crawl được: {name}")
        except Exception as e:
            print(f" ⏭️ LỖI khi xử lý '{name}': {str(e)}")
            continue
    
    driver.quit()
    print("\n Hoàn thành crawl!")