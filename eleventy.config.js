import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";

export default function (eleventyConfig) {
  eleventyConfig.addPassthroughCopy("src/style.css");
  eleventyConfig.addPassthroughCopy("src/index.js");
  eleventyConfig.addPassthroughCopy("src/static");

  eleventyConfig.addFilter("assetVersion", (path) =>
    createHash("sha256").update(readFileSync(`src/${path}`)).digest("hex").slice(0, 12)
  );

  eleventyConfig.setNunjucksEnvironmentOptions({ autoescape: true });
  eleventyConfig.addFilter("searchTerms", (item) => [
    item.title || item.label,
    item.search,
    item.description,
    item.primaryUrlLabel,
    ...(item.links ?? []).map((link) => link.label),
  ].filter(Boolean).join(" "));

  return {
    dir: {
      input: "src",
      output: "_site",
      includes: "_includes",
      data: "_data",
    },
  };
}
