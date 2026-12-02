import { readFile } from "node:fs/promises";

const sectionSubtitles = new Map([
  ["work-bench", "Everyday essentials"],
  ["entertainment", "Off the clock"],
  ["nerd-alert", "For the curious"],
  ["experiments", "Things in progress"],
  ["personal-tools", "Made with intention"],
  ["cnn", "Work resources"],
  ["resources", "Keep exploring"],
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
    section.subtitle ||= sectionSubtitles.get(section.id);
    section.rows = [];
    section.features = [];
    for (const item of section.items) {
      if (item.isProject) projects += 1;
      destinations.add(item.primaryUrl);
      const link = {
        title: item.title,
        url: item.primaryUrl,
        description: item.description,
        label: item.primaryUrlLabel,
        search: item.search,
        imageUrl: item.imageUrl,
        illustration: item.title === "Take It Personal" && !item.imageUrl,
      };
      (item.presentation === "featured" ? section.features : section.rows).push(link);
    }
  }

  const builtAt = new Date();
  data.stats = {
    links: destinations.size,
    projects,
    builtAt: {
      iso: builtAt.toISOString(),
      label: new Intl.DateTimeFormat("en-US", {
        month: "short", day: "numeric", year: "numeric", timeZone: "America/New_York",
      }).format(builtAt),
    },
  };
  return data;
}
