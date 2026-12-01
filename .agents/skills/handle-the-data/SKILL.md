---
name: handle-the-data
description: Validate and publish my-links content from the Links CMS Airtable base.
---

# Handle the data

Follow the [publishing instructions](../../../README.md#publish-content).
Read the base and field IDs from `data/airtable-schema.json`. Use
`python3 scripts/doctor.py --online` to check read access and
`npm run build:cloudflare` to validate real records locally. Run `npm test`
when credentials are unavailable.

Content is edited in Airtable and published by the private Cloudflare deploy
hook for `main`. Keep the Airtable token and the hook URL out of source,
chat, and logs. Report the affected record if validation fails.
