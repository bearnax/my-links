import { readFile } from "node:fs/promises";

const favoriteIcons = new Map([
  ["www.youtube.com", "static/logos/youtube.png"],
  ["www.twitch.tv", "static/logos/twitch.png"],
  ["www.gmail.com", "static/logos/gmail.webp"],
]);

export default async function () {
  const path = process.env.LINKS_DATA_PATH;
  if (!path) {
    throw new Error("LINKS_DATA_PATH is missing. Use npm run build or npm run build:cloudflare.");
  }
  const data = JSON.parse(await readFile(path, "utf8"));
  const destinations = new Set(data.favorites.map((favorite) => favorite.url));
  let projects = 0;

  for (const section of data.sections) {
    for (const item of section.items) {
      if (item.isProject) projects += 1;
      if (item.primaryUrl) destinations.add(item.primaryUrl);
      for (const link of item.links ?? []) destinations.add(link.url);
    }
  }

  for (const favorite of data.favorites) {
    const hostname = URL.canParse(favorite.url) ? new URL(favorite.url).hostname : "";
    favorite.icon = favoriteIcons.get(hostname);
  }

  destinations.delete("");
  data.stats = { links: destinations.size, projects };
  return data;
}
