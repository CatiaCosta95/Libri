# Social Network API (FastAPI + MongoDB, Redis, Cassandra)

A demo API that uses **MongoDB** (profiles, posts), **Redis** (like counters), and **Cassandra** (timelines, fan-out) in a single FastAPI app. See **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** for the architecture overview and diagram.

---

## Quick start

Run all services:

```bash
docker-compose up --build
```

The app waits for Cassandra to be ready before accepting requests.

- **API:** http://localhost:8000  
- **Swagger UI:** http://localhost:8000/docs  
- **Architecture & diagram:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

## Endpoints

- **POST /users** – Create user profile (MongoDB)
- **POST /posts** – Create post (MongoDB) and fan-out to followers' timelines (Cassandra)
- **POST /like/{post_id}** – Increment like counter (Redis)
- **GET /feed/{user_id}** – Get timeline (Cassandra) hydrated with post content (MongoDB) and like counts (Redis)

---

## How to test the API

### Option 1: Swagger UI (easiest)

1. Open **http://localhost:8000/docs** in your browser.
2. Use **POST /users** to create a user (fill `user_id`, `name`, `email`; optional: `bio`, `avatar_url`, etc.).
3. Use **POST /posts** to create a post (fill `author_id` with a user UUID, `content`).
4. Use **POST /like/{post_id}** to like a post (paste a post UUID from the previous response).
5. Use **GET /feed/{user_id}** to get that user’s feed (posts + like counts).

### Option 2: curl (bash/WSL/Git Bash)

```bash
# 1. Create two users (replace UUIDs with your own or use these)
curl -X POST http://localhost:8000/users -H "Content-Type: application/json" -d "{\"user_id\":\"11111111-1111-1111-1111-111111111111\",\"name\":\"Alice\",\"email\":\"alice@example.com\",\"bio\":\"Hello world\"}"
curl -X POST http://localhost:8000/users -H "Content-Type: application/json" -d "{\"user_id\":\"22222222-2222-2222-2222-222222222222\",\"name\":\"Bob\",\"email\":\"bob@example.com\"}"

# 2. Add follower: Bob follows Alice (so Bob sees Alice's posts)
# Do this in MongoDB (see "Checking the databases" below) or via an app that writes to followers.

# 3. Create a post as Alice
curl -X POST http://localhost:8000/posts -H "Content-Type: application/json" -d "{\"author_id\":\"11111111-1111-1111-1111-111111111111\",\"content\":\"My first post!\"}"

# 4. Like the post (use post_id from the response above)
curl -X POST http://localhost:8000/like/PASTE_POST_ID_HERE

# 5. Get Bob's feed (or Alice's)
curl http://localhost:8000/feed/22222222-2222-2222-2222-222222222222
```

### Option 3: Python script

From the project root (with the API running):

```bash
pip install requests
python scripts/test_api.py
```

The script creates two users, one post, likes it twice, and fetches the feed. It prints the user IDs so you can add a follower in MongoDB and test fan-out.

### Option 4: PowerShell

```powershell
$alice = "11111111-1111-1111-1111-111111111111"
$body = @{ user_id = $alice; name = "Alice"; email = "alice@example.com"; bio = "Hello" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://localhost:8000/users" -Method Post -Body $body -ContentType "application/json"

# Create post, then like, then get feed (use post_id from create response)
$postBody = @{ author_id = $alice; content = "My first post!" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://localhost:8000/posts" -Method Post -Body $postBody -ContentType "application/json"
Invoke-RestMethod -Uri "http://localhost:8000/feed/$alice" -Method Get
```

---

## Access databases from the command line (Docker)

Run these from your host terminal (no need to `docker exec` into the app container). Container names assume you started the stack from the project directory with `docker-compose up` (e.g. `python-api-mongodb-1`). If your folder name differs, run `docker ps` and use the actual container names.

### MongoDB

**Interactive shell (open mongosh inside the container):**

```bash
docker exec -it python-api-mongodb-1 mongosh
```

Then at the `mongosh>` prompt:

```javascript
use social

// List all users (profiles)
db.users.find().pretty()

// List all posts
db.posts.find().pretty()

// List followers (user_id = who is followed, follower_id = who follows)
db.followers.find().pretty()
```

**One-liner from host (run a single command inside the container):**

```bash
docker exec python-api-mongodb-1 mongosh --quiet --eval "use social; db.users.find().forEach(printjson)"
docker exec python-api-mongodb-1 mongosh --quiet --eval "use social; db.posts.find().forEach(printjson)"
docker exec python-api-mongodb-1 mongosh --quiet --eval "use social; db.followers.find().forEach(printjson)"
```

**Add a follower (so fan-out works, e.g. Bob follows Alice):** run `docker exec -it python-api-mongodb-1 mongosh`, then:

```javascript
use social
db.followers.insertOne({
  user_id: "11111111-1111-1111-1111-111111111111",   // Alice
  follower_id: "22222222-2222-2222-2222-222222222222" // Bob
})
```

### Redis

**Interactive shell (open redis-cli inside the container):**

```bash
docker exec -it python-api-redis-1 redis-cli
```

Then at the `127.0.0.1:6379>` prompt:

```bash
KEYS like:*
GET like:<post_id>
```

**One-liner from host:**

```bash
docker exec python-api-redis-1 redis-cli KEYS "like:*"
docker exec python-api-redis-1 redis-cli GET "like:<post_id>"
```

### Cassandra

**Interactive shell (open cqlsh inside the container):**

```bash
docker exec -it python-api-cassandra-1 cqlsh
```

Then at the `cqlsh>` prompt:

```sql
USE social;

SELECT * FROM timeline;

SELECT * FROM timeline WHERE user_id = 11111111-1111-1111-1111-111111111111;
```

**One-liner from host:**

```bash
docker exec python-api-cassandra-1 cqlsh -e "USE social; SELECT * FROM timeline;"
```

(UUIDs in CQL can be written as above or in quotes.)

---

## Testing fan-out

To see posts in a user's feed, add follower relations in MongoDB so that when you create a post, it is fanned out to those users. Example (after creating two users with `user_id` A and B):

```javascript
// In MongoDB `social.followers` collection, add: B follows A (so B sees A's posts)
db.followers.insertOne({ user_id: "<A's UUID>", follower_id: "<B's UUID>" })
```

Then create a post as user A; user B's feed will include it.
