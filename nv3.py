import requests
import re
import random
from time import sleep
from multiprocessing import Pool, Manager, Lock
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def load_proxies():
    with open("proxynylon.txt") as f:
        return [line.strip() for line in f if line.strip().startswith("http")]

proxies = load_proxies()

def generate_user_agent():
    platforms = [
        "Windows NT 10.0; Win64; x64",
        "Macintosh; Intel Mac OS X 10_15_7",
        "X11; Linux x86_64",
        "iPhone; CPU iPhone OS 15_4 like Mac OS X",
        "Android 11; Mobile"
    ]
    browsers = [
        "Mozilla/5.0 ({platform}) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{major}.{minor}.0.0 Safari/537.36",
        "Mozilla/5.0 ({platform}) Gecko/20100101 Firefox/{major}.0",
        "Mozilla/5.0 ({platform}) AppleWebKit/537.36 (KHTML, like Gecko) Safari/{major}.{minor}.0",
    ]
    major = random.randint(100, 131)
    minor = random.randint(0, 9)
    platform = random.choice(platforms)
    browser = random.choice(browsers).format(platform=platform, major=major, minor=minor)
    return browser

def vote_poll(shared_counter, lock):
    poll_id = "15804505"
    answer_id = "69625125"
    encoded_url = "https%3A//nylonmanila.com/pop-culture/big-bold-brave-awards-2025-biggest-ship/"
    base_nonce_url = f"https://poll.fm/n/d3d717a0881227e610cdd1ffa9ecf181/{poll_id}"

    headers = {
        "User-Agent": generate_user_agent(),
        "Referer": "https://nylonmanila.com/",
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
    }

    try:
        session = requests.Session()

        # STEP 1: Get NONCE using LOCAL IP (no proxy)
        r1 = session.get(base_nonce_url, headers=headers, verify=False, timeout=15)
        nonce_match = re.search(r"PDV_n15804505='(.*?)';", r1.text)
        if not nonce_match:
            print("❌ Nonce not found.")
            return
        nonce = nonce_match.group(1)

        # Pick a random proxy for the next steps
        proxy_url = random.choice(proxies)
        proxy_dict = {
            "http": proxy_url,
            "https": proxy_url,
        }

        # STEP 2: Get math & maths_key using proxy
        math_url = (
            f"https://polls.polldaddy.com/vote-js.php?"
            f"p={poll_id}&b=0&a={answer_id},&o=&va=16&cookie=0&"
            f"tags={poll_id}-src:poll-oembed-simple&n={nonce}&url={encoded_url}"
        )
        r2 = session.get(math_url, headers=headers, proxies=proxy_dict, verify=False, timeout=15)
        math_match = re.search(r'<p>(\d+)\s*\+\s*(\d+)\s*=', r2.text)
        key_match = re.search(r'name="maths_key"\s+value="([a-f0-9]{32})"', r2.text)

        if not math_match or not key_match:
            print("❌ Math or key not found.")
            return

        num1, num2 = int(math_match.group(1)), int(math_match.group(2))
        answer = num1 + num2
        maths_key = key_match.group(1)

        # STEP 3: Submit vote using same proxy
        vote_url = (
            f"https://polls.polldaddy.com/vote-js.php?"
            f"p={poll_id}&b=0&a={answer_id},&o=&va=16&cookie=0&"
            f"tags={poll_id}-src:poll-oembed-simple&n={nonce}&url={encoded_url}&"
            f"maths=1&answer={answer}&maths_key={maths_key}"
        )
        r3 = session.get(vote_url, headers=headers, proxies=proxy_dict, verify=False, timeout=15)

        if r3.status_code == 200 and ("Thank you for voting!" in r3.text or len(r3.text) > 5000):
            with lock:
                shared_counter.value += 1
                print(f"[{shared_counter.value}] ✅ Voted {num1} + {num2} = {answer}")
        else:
            print("❌ Vote failed (unexpected response)")

    except Exception as e:
        print(f"❌ Error: {e}")

def run_multiprocess_votes(vote_target=3000, workers=10):
    with Manager() as manager:
        shared_counter = manager.Value('i', 0)
        lock = manager.Lock()
        pool = Pool(processes=workers)

        for _ in range(vote_target):
            pool.apply_async(vote_poll, args=(shared_counter, lock))

        pool.close()
        pool.join()

if __name__ == "__main__":
    run_multiprocess_votes(vote_target=300000, workers=10)
