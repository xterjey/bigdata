#!/usr/bin/env python3
"""
Perfect script to download all GitHub Security Advisories
Features:
- Resume from last position
- Rate limiting with retry
- Progress tracking
- Error handling
- Save incrementally
"""
import json
import time
import os
import sys

INPUT_FILE = '/workspace/project/bigdata/github_advisories.json'
OUTPUT_FILE = '/workspace/project/bigdata/github_advisories.json'

def load_existing():
    """Load existing advisories if file exists"""
    if os.path.exists(INPUT_FILE):
        with open(INPUT_FILE, 'r') as f:
            data = json.load(f)
        return data.get('advisories', [])
    return []

def save_data(advisories):
    """Save advisories to file"""
    output = {'advisories': advisories, 'total': len(advisories)}
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f'✓ Saved {len(advisories)} advisories ({os.path.getsize(OUTPUT_FILE)/1024/1024:.1f} MB)')

def download_advisories():
    """Download all GitHub advisories with resume capability"""
    import requests
    
    # Load existing data
    all_advisories = load_existing()
    start_page = (len(all_advisories) // 100) + 1
    
    print(f'📂 Loaded {len(all_advisories)} existing advisories')
    print(f'📄 Starting from page {start_page}')
    print('-' * 50)
    
    # Setup headers
    token = os.environ.get('GITHUB_TOKEN', '')
    headers = {
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'X-GitHub-Api-Version': '2022-11-28',
    }
    if token:
        headers['Authorization'] = f'Bearer {token}'
        print('🔐 Using GitHub token for higher rate limits')
    else:
        print('⚠️  No GitHub token - using unauthenticated rate limits')
    
    print('-' * 50)
    
    page = start_page
    consecutive_errors = 0
    max_consecutive_errors = 5
    
    while True:
        print(f'📥 Page {page}...', end=' ', flush=True)
        
        try:
            response = requests.get(
                'https://api.github.com/advisories',
                headers=headers,
                params={'per_page': 100, 'page': page},
                timeout=30
            )
            
            # Handle rate limiting
            if response.status_code == 403:
                remaining = response.headers.get('X-RateLimit-Remaining', 'unknown')
                reset_time = response.headers.get('X-RateLimit-Reset', '')
                if reset_time:
                    wait_time = int(reset_time) - int(time.time()) + 1
                    print(f'⏳ Rate limited! Waiting {wait_time}s...')
                    time.sleep(min(wait_time, 60))
                    continue
                else:
                    print('⏳ Rate limited! Waiting 60s...')
                    time.sleep(60)
                    continue
            
            # Handle other errors
            if response.status_code != 200:
                print(f'❌ HTTP {response.status_code}')
                consecutive_errors += 1
                if consecutive_errors >= max_consecutive_errors:
                    print(f'❌ Too many errors, stopping at page {page}')
                    break
                time.sleep(5)
                continue
            
            data = response.json()
            
            if not data:
                print('✅ No more data')
                break
            
            # Add new advisories
            all_advisories.extend(data)
            print(f'✅ Got {len(data)}, Total: {len(all_advisories)}')
            
            # Save periodically (every 10 pages)
            if page % 10 == 0:
                save_data(all_advisories)
            
            # Check if we've reached the end
            if len(data) < 100:
                print('✅ Reached end of data')
                break
            
            consecutive_errors = 0
            page += 1
            time.sleep(0.3)  # Rate limiting
            
        except requests.exceptions.Timeout:
            print('⏰ Timeout')
            consecutive_errors += 1
            time.sleep(5)
        except requests.exceptions.ConnectionError as e:
            print(f'🌐 Connection error: {e}')
            consecutive_errors += 1
            time.sleep(10)
        except KeyboardInterrupt:
            print('\n⛔ Interrupted by user')
            break
        except Exception as e:
            print(f'❌ Error: {e}')
            consecutive_errors += 1
            time.sleep(5)
    
    # Final save
    print('-' * 50)
    save_data(all_advisories)
    print(f'🎉 Done! Total: {len(all_advisories)} advisories')
    
    return all_advisories

if __name__ == '__main__':
    print('🚀 GitHub Security Advisories Downloader')
    print('=' * 50)
    download_advisories()