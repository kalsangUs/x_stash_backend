# X (Twitter) bookmarks API

FastAPI app that signs you in with Twitter (OAuth 2.0 PKCE) and fetches **all** your bookmarked tweets using the official [X API v2](https://developer.x.com/en/docs/twitter-api) bookmarks endpoint.

## Setup

### 1. X Developer account and app

1. Go to [developer.x.com](https://developer.x.com) and create a project and app.
2. In the app’s **User authentication settings**, enable **OAuth 2.0** and add:
   - **Callback URI / Redirect URL**: `http://localhost:8000/auth/callback` (or your deployed callback URL).
   - **Type of App**: e.g. Web App.
   - **Permissions**: enable **Read** (and **Bookmark read** if listed).
3. Under **Keys and tokens**, note:
   - **OAuth 2.0 Client ID**
   - **OAuth 2.0 Client Secret** (generate if needed).

### 2. Environment variables

Create a `.env` in the project root (or export these):

```bash
# Required for OAuth 2.0 and API calls
TWITTER_CLIENT_ID=your_oauth2_client_id
TWITTER_CLIENT_SECRET=your_oauth2_client_secret

# Optional; default is http://localhost:8000/auth/callback
TWITTER_REDIRECT_URI=http://localhost:8000/auth/callback
```

**Do not commit `.env` or real secrets.** Use a `.env.example` (without secrets) if you share the repo.

### 3. Install and run

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

Open [http://localhost:8000](http://localhost:8000).

## Usage

1. **Sign in**: Open **GET** [http://localhost:8000/auth/login](http://localhost:8000/auth/login).  
   You’ll be redirected to X to authorize the app, then back to `/auth/callback`. Tokens are stored in memory for this demo.

2. **Get bookmarks**: **GET** [http://localhost:8000/bookmarks](http://localhost:8000/bookmarks).  
   Returns all bookmarked tweets (paginated under the hood; API returns up to 800 most recent bookmarks).

3. **Docs**: [http://localhost:8000/docs](http://localhost:8000/docs).

## API summary

| Endpoint           | Description                                      |
|--------------------|--------------------------------------------------|
| `GET /`            | Short description and links                      |
| `GET /auth/login`  | Start OAuth 2.0; redirects to X to sign in       |
| `GET /auth/callback` | OAuth callback; exchange code for tokens      |
| `GET /bookmarks`   | Fetch all bookmarked tweets (requires auth)      |

## Notes

- **Token storage**: This demo keeps tokens in memory. For production, store and retrieve access/refresh tokens per user (e.g. in a DB or Redis) and use a proper session/cookie or user identifier.
- **Scopes**: The app requests `tweet.read`, `users.read`, and `bookmark.read` so it can read the authenticated user and their bookmarks.
- **Rate limits**: Bookmarks endpoint is limited (e.g. 180 requests per 15 minutes per user); pagination is handled automatically.
