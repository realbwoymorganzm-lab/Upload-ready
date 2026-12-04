# Upload Ready

An MCP server that prepares and checks YouTube upload text inside your AI assistant. It has presets for Afrobeats, Zamrock and Dancehall, and works for other niches too.

## Tools

| Tool | What you get |
|---|---|
| `make_upload_pack` | Title, description, tags and hashtags for a new video, already checked |
| `check_upload` | Problems and warnings for text you wrote yourself |
| `build_hashtags` | A short, clean set of hashtags |
| `build_tags` | Tags with spelling variants, within the 500 character limit |

## Try saying

- "Make an upload pack for my Zamrock song Copper Sun, from Lusaka."
- "Check this title and description before I publish."

## Go live from a phone browser

1. On github.com, create a repository. Tap **Add file > Upload files**, choose `main.py`, `requirements.txt` and `README.md`, and commit. If a button is missing, turn on "Desktop site".
2. At horizon.prefect.io, sign in, create an organization, connect GitHub and pick the repository.
3. Name the server, set the entrypoint to `main.py:mcp`, create it and wait for "Live".
4. On claude.ai, go to **Customize > Connectors > + Add > Add custom connector**. Paste your server link (it ends in `.fastmcp.app/mcp`) and sign in when asked.

Already deployed the starter server? Replace its files in the same repository and it redeploys by itself. Free Claude accounts allow one custom connector.

## Make it yours

Edit the `GENRES` list in `main.py` to add genres, or to fix any hashtag or tag you would not use yourself.

## Draft store listing

**Name:** Upload Ready

**Short line:** Check your YouTube title, description, tags and hashtags before you publish.

**Description:** Upload Ready builds paste-ready upload text and catches costly mistakes: titles that are too long, tags over the limit, characters YouTube does not accept, and too many hashtags. Includes presets for Afrobeats, Zamrock and Dancehall.

## Honest limits

- YouTube says tags play a minimal role in discovery. This tool saves time and prevents mistakes. It does not promise views or subscribers.
- It does not use the YouTube API or show live YouTube data.
- The code saves nothing.
- Not affiliated with or endorsed by YouTube.

## Before selling

- Horizon's free tier is for personal projects. Customers will need a marketplace or other hosting.
- Check that the marketplace can pay out to your country.
- Search for the name "Upload Ready" first, in case someone already uses it.
