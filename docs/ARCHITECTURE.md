# Architecture Overview

This document describes the architecture of the Social Network API: how the FastAPI application uses MongoDB, Redis, and Cassandra together.

---

## High-Level Diagram

The API is a single FastAPI application that talks to three data stores, each used for a different concern.

![Architecture diagram](diagram.png)

- **Clients** send HTTP requests to the **API**.
- The **Python App** (FastAPI) handles requests and reads/writes to each store as needed.
- **MongoDB**: user profiles and post content (documents).
- **Redis**: like counters (and optionally sessions).
- **Cassandra**: per-user timelines; fan-out writes post IDs to followers’ partitions.

---

## Role of Each Database

| Store      | Role |
|-----------|------|
| **MongoDB** | User profiles (complex documents) and post content (body, author, etc.). |
| **Redis**   | Like counters per `post_id` (e.g. key `like:{post_id}`); optionally sessions. |
| **Cassandra** | Per-user timeline: `(user_id, post_id, created_at)`. Used for feed ordering and fan-out: when a user posts, their post ID is written to each follower’s timeline partition. |

---

## Request Flows

### POST /users

- Request body is validated (Pydantic) and stored as one document in MongoDB `users` collection.
- No Redis or Cassandra involved.

### POST /posts

1. Post document (author_id, content, created_at, post_id) is written to MongoDB `posts`.
2. Followers of the author are read from MongoDB `followers` (e.g. `user_id` = author, `follower_id` = follower).
3. For each follower (and the author), one row is written in Cassandra `timeline` (`user_id`, `post_id`, `created_at`).
- Redis is not used.

### POST /like/{post_id}

- Redis: `INCR like:{post_id}`.
- MongoDB and Cassandra are not used.

### GET /feed/{user_id}

1. Cassandra: read timeline for `user_id` → list of `(post_id, created_at)` ordered by time (newest first).
2. MongoDB: batch-fetch post documents by those `post_id`s.
3. Redis: for each post, `GET like:{post_id}` to get like count.
- Response: ordered list of hydrated posts (content + like count).

---

## Data Layout

### MongoDB (database: `social`)

- **users**: one document per user (`_id` = user UUID, plus name, email, bio, avatar_url, etc.).
- **posts**: one document per post (`_id` = post UUID, author_id, content, created_at).
- **followers**: follow graph (`user_id` = who is followed, `follower_id` = who follows).

### Redis

- Keys: `like:{post_id}` (string value = integer count).
- Incremented with `INCR` on each like.

### Cassandra (keyspace: `social`)

- **timeline**: `(user_id UUID, created_at TIMESTAMP, post_id UUID)`, `PRIMARY KEY (user_id, created_at)`, `CLUSTERING ORDER BY (created_at DESC)`.
- One row per (user, post) in that user’s feed; fan-out writes one row per follower (and author) when a post is created.

---

## Startup: Waiting for Cassandra

Cassandra takes longer to become ready than MongoDB and Redis. The app does **not** start serving HTTP until Cassandra is ready:

1. On startup (lifespan), the app connects to MongoDB and Redis.
2. It then runs a **Cassandra ready check** in a loop (with backoff and max retries): open a session and run a trivial CQL query (e.g. `SELECT now() FROM system.local`).
3. When that succeeds, it creates the keyspace and `timeline` table if they do not exist.
4. Only then does the app yield from the lifespan context and accept requests.

So the Python server waits for Cassandra to be ready before starting; no separate healthcheck image is required for Cassandra in Docker Compose.

---

## Technology Choices

- **Motor**: async MongoDB driver for FastAPI’s async event loop.
- **redis-py** (async): Redis for non-blocking like increments and optional sessions.
- **cassandra-driver**: synchronous; Cassandra calls are run in a thread executor so they do not block the event loop.
- **UUIDs** for users and posts across MongoDB and Cassandra so timeline keys match document IDs for hydration.

This design gives a single deployable stack (`docker-compose up`) with clear separation: MongoDB for documents, Redis for counters, Cassandra for scalable timeline storage and fan-out.
