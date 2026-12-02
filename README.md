# my-links

Will’s directory of projects, tools, and useful links. The site is built with
Eleventy and published through Cloudflare Pages.

## Publish content

Edit records in the **Links CMS** Airtable base. To publish, run your private
Cloudflare deploy hook for `main` and check the resulting production build in
**Workers & Pages → wills-links-preview → Deployments**. After a successful
deployment, verify the change on [Will’s Links](https://links.willbrodnax.com/).
If a build fails, read the build log, correct the record named in the error, and
run the hook again. The previous successful deployment remains available.

Assign each item to a section and enter one destination in **Primary URL**.
Use **Favorite** to also show that destination in Favorites. Choose **Featured**
for a full-width row. A short description and a stable public HTTPS image URL are
optional. Use **Is Project** to include the item in the Projects count.

## Cloudflare settings

The Git-connected Pages project uses `main` as its production branch,
`npm run build:cloudflare` as the build command, and `_site` as the output
directory. Use the default repository root and Node 22. Set `AIRTABLE_TOKEN`
in the Production environment’s **Variables and Secrets** with
`data.records:read` scoped to Links CMS. Configure a separate Preview secret
only for trusted branches that need to build with live data. Keep the deploy
hook URL private.

Cloudflare builds the site from a temporary, validated snapshot of Airtable.
Keep GitHub for source and pull request checks. For rollback, select a
previous successful **production** deployment in the Cloudflare dashboard.
Use the deployment details to see when that version was published.

## Develop and troubleshoot

```sh
npm ci
npm run serve           # local server with a synthetic fixture
npm test                # offline static build and importer tests
npm run build:cloudflare # live build with AIRTABLE_TOKEN
```

`tests/fixtures/airtable.json` supplies the local and CI data. The links are
rendered as static HTML. The frontend script adds inline search and theme switching. Section subtitles
come from **Sub Title**, with design copy as a fallback for known sections.
The date in the toolbar is the build date.

`python3 scripts/doctor.py --online` verifies that a supplied
`AIRTABLE_TOKEN` can read both tables. If a field has been replaced, run
`python3 scripts/doctor.py --refresh` with `schema.bases:read` for Links CMS,
review the changes to `data/airtable-schema.json`, and submit the mapping
update in a PR. The command reads metadata and writes only the local mapping.
