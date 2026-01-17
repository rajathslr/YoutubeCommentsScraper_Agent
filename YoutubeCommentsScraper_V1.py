import time
import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException

def setup_driver(headless=False):
    """
    Setup Chrome driver with options.
    Set headless=True to run without opening browser window.
    """
    chrome_options = Options()
    
    if headless:
        chrome_options.add_argument('--headless')
    
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-blink-features=AutomationControlled')
    chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    # Initialize driver (make sure chromedriver is in PATH or specify path)
    driver = webdriver.Chrome(options=chrome_options)
    return driver

def scroll_to_load_comments(driver, num_scrolls=5):
    """
    Scroll down to load more comments.
    YouTube loads comments dynamically as you scroll.
    """
    print("Scrolling to load comments...")
    
    # Scroll to comments section first
    try:
        driver.execute_script("window.scrollTo(0, 800);")
        time.sleep(2)
    except:
        pass
    
    last_height = driver.execute_script("return document.documentElement.scrollHeight")
    
    for i in range(num_scrolls):
        # Scroll down
        driver.execute_script("window.scrollTo(0, document.documentElement.scrollHeight);")
        time.sleep(2)  # Wait for comments to load
        
        # Calculate new scroll height
        new_height = driver.execute_script("return document.documentElement.scrollHeight")
        
        print(f"Scroll {i+1}/{num_scrolls} completed")
        
        # Break if no new content loaded
        if new_height == last_height:
            print("Reached end of comments")
            break
        
        last_height = new_height

def extract_comments(driver, max_comments=100):
    """
    Extract comments from the loaded YouTube page.
    """
    comments_data = []
    
    try:
        # Wait for comments to load
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "ytd-comment-thread-renderer"))
        )
        
        # Find all comment threads
        comment_elements = driver.find_elements(By.CSS_SELECTOR, "ytd-comment-thread-renderer")
        
        print(f"\nFound {len(comment_elements)} comments on page")
        
        for idx, comment_elem in enumerate(comment_elements[:max_comments]):
            try:
                # Extract author name
                author = comment_elem.find_element(By.CSS_SELECTOR, "#author-text").text.strip()
                
                # Extract comment text
                comment_text = comment_elem.find_element(By.CSS_SELECTOR, "#content-text").text.strip()
                
                # Extract published date
                try:
                    date = comment_elem.find_element(By.CSS_SELECTOR, "yt-formatted-string.published-time-text a").text.strip()
                except:
                    date = "N/A"
                
                # Extract like count
                try:
                    likes = comment_elem.find_element(By.CSS_SELECTOR, "#vote-count-middle").text.strip()
                    likes = likes if likes else "0"
                except:
                    likes = "0"
                
                # Extract reply count
                try:
                    reply_count_elem = comment_elem.find_elements(By.CSS_SELECTOR, "#more-replies span")
                    reply_count = reply_count_elem[0].text if reply_count_elem else "0"
                except:
                    reply_count = "0"
                
                comment_data = {
                    'author': author,
                    'text': comment_text,
                    'published': date,
                    'likes': likes,
                    'replies': reply_count
                }
                
                comments_data.append(comment_data)
                
            except Exception as e:
                print(f"Error extracting comment {idx + 1}: {str(e)}")
                continue
        
        return comments_data
    
    except TimeoutException:
        print("Comments section not found or took too long to load")
        return []
    except Exception as e:
        print(f"Error extracting comments: {str(e)}")
        return []

def save_to_json(data, filename='youtube_comments.json'):
    """Save comments to JSON file."""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"\n✓ Saved {len(data)} comments to {filename}")

def save_to_csv(data, filename='youtube_comments.csv'):
    """Save comments to CSV file."""
    import csv
    
    if not data:
        return
    
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    
    print(f"✓ Saved {len(data)} comments to {filename}")

def main():
    print("=" * 60)
    print("YouTube Comments Scraper (Selenium)")
    print("=" * 60)
    
    # Get URL from user
    url = input("\nEnter YouTube video URL: ").strip()
    
    if not url:
        print("No URL provided. Exiting.")
        return
    
    # Get number of scrolls (more scrolls = more comments loaded)
    try:
        num_scrolls = int(input("How many times to scroll? (default: 10): ") or "10")
    except ValueError:
        num_scrolls = 10
    
    # Get max comments to extract
    try:
        max_comments = int(input("Maximum comments to extract? (default: 100): ") or "100")
    except ValueError:
        max_comments = 100
    
    # Ask about headless mode
    headless_input = input("Run in headless mode (no browser window)? (y/n, default: n): ").lower()
    headless = headless_input == 'y'
    
    driver = None
    
    try:
        print("\n[1/4] Setting up Chrome driver...")
        driver = setup_driver(headless=headless)
        
        print(f"[2/4] Loading YouTube video...")
        driver.get(url)
        time.sleep(3)  # Wait for initial page load
        
        print(f"[3/4] Scrolling to load comments...")
        scroll_to_load_comments(driver, num_scrolls)
        
        print(f"[4/4] Extracting comments...")
        comments = extract_comments(driver, max_comments)
        
        if comments:
            print(f"\n{'='*60}")
            print(f"Successfully extracted {len(comments)} comments!")
            print(f"{'='*60}")
            
            # Display first 3 comments
            print("\nPreview (first 3 comments):\n")
            for i, comment in enumerate(comments[:3], 1):
                print(f"Comment {i}:")
                print(f"  Author: {comment['author']}")
                print(f"  Published: {comment['published']}")
                print(f"  Likes: {comment['likes']}")
                print(f"  Text: {comment['text'][:150]}{'...' if len(comment['text']) > 150 else ''}")
                print("-" * 60)
            
            # Save to files
            save_to_json(comments)
            save_to_csv(comments)
            
        else:
            print("\nNo comments were extracted. The video might have comments disabled.")
    
    except Exception as e:
        print(f"\nError: {str(e)}")
    
    finally:
        if driver:
            print("\nClosing browser...")
            driver.quit()
        print("Done!")

if __name__ == "__main__":
    main()