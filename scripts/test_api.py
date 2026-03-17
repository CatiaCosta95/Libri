#!/usr/bin/env python3
"""
Test script for the Social Network API.
Run with: python scripts/test_api.py
Requires: pip install requests
API must be running: docker-compose up
"""
import sys
from uuid import uuid4

import requests

BASE_URL = "http://localhost:8000"


def main():
    print("Testing Social Network API at", BASE_URL)
    print()

    # 1. Create two users (random UUIDs so script can be run multiple times)
    alice_id = str(uuid4())
    bob_id = str(uuid4())

    print("1. Creating users (Alice, Bob)...")
    for user_id, name, email in [
        (alice_id, "Alice", "alice@example.com"),
        (bob_id, "Bob", "bob@example.com"),
    ]:
        r = requests.post(
            f"{BASE_URL}/users",
            json={
                "user_id": user_id,
                "name": name,
                "email": email,
                "bio": f"Hi, I'm {name}.",
            },
            timeout=10,
        )
        r.raise_for_status()
        print(f"   Created user: {r.json()['name']} ({r.json()['user_id']})")
    print()

    # 2. Create a post as Alice
    print("2. Creating a post as Alice...")
    r = requests.post(
        f"{BASE_URL}/posts",
        json={
            "author_id": alice_id,
            "content": "Hello world! This is my first post.",
        },
        timeout=10,
    )
    r.raise_for_status()
    post = r.json()
    post_id = post["post_id"]
    print(f"   Created post: {post_id}")
    print(f"   Content: {post['content']}")
    print()

    # 3. Like the post (twice to show counter)
    print("3. Liking the post...")
    for _ in range(2):
        r = requests.post(f"{BASE_URL}/like/{post_id}", timeout=10)
        r.raise_for_status()
    likes = r.json()
    print(f"   Likes: {likes['likes']}")
    print()

    # 4. Get Alice's feed (she sees her own post)
    print("4. Getting Alice's feed...")
    r = requests.get(f"{BASE_URL}/feed/{alice_id}", timeout=10)
    r.raise_for_status()
    feed = r.json()
    print(f"   Feed has {len(feed)} post(s)")
    for item in feed:
        print(f"   - {item['content'][:50]}... | likes: {item['likes']}")
    print()

    print("All requests succeeded.")
    print()
    print("User IDs from this run (for manual fan-out test in MongoDB):")
    print(f"  Alice: {alice_id}")
    print(f"  Bob:   {bob_id}")
    print("To test fan-out: db.followers.insertOne({ user_id: <alice>, follower_id: <bob> })")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except requests.RequestException as e:
        print("Request failed:", e, file=sys.stderr)
        if hasattr(e, "response") and e.response is not None:
            print("Response:", e.response.text, file=sys.stderr)
            try:
                print("Detail:", e.response.json(), file=sys.stderr)
            except Exception:
                pass
        sys.exit(1)
