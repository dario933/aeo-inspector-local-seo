# AEO Inspector · City Page SEO

**Can you tell two service areas apart with the city names covered up?** Give your agent two or more location pages and get a brief about what a customer can actually do in each place.

In our [fictional pickup example](skills/city-page-seo/references/example.md), Omaha and Council Bluffs share **85.4%** of their four-token phrases. One sentence still matters to a customer who wants to book a weekend pickup.

> Saturday pickup closes at noon on Friday.

The local team can verify that deadline. Adding the same sentence to every city without checking would be a mistake.

## Try it in your agent

[Read the instructions](skills/city-page-seo/SKILL.md) and review the files first. Install the folder `skills/city-page-seo` in a compatible agent, or select it using the [skills CLI](https://github.com/vercel-labs/skills).

```sh
npx skills add dario933/aeo-inspector-local-seo --skill city-page-seo
```

Try this with the [sample pages](skills/city-page-seo/references/demo.json) and the fictional dispatch note in the example.

> Compare these pages for someone trying to arrange a Saturday pickup. Which passages could be swapped between cities? What should the editor keep? Quote one piece of evidence per page and give the dispatch lead one question.

Use only public or redacted input that you have permission to share with the chosen agent. The instructions require no external service. Your agent's own data policies and pricing apply.

## Run the comparison offline

The bundled helper works independently with Python 3.10 or newer. From a local copy of this repository, run

```sh
python skills/city-page-seo/scripts/compare.py skills/city-page-seo/references/demo.json
```

| Pair | Shared phrase overlap | Question for the editor |
| --- | ---: | --- |
| Lincoln and Omaha | 100% | What can customers do differently in each city? |
| Lincoln and Council Bluffs | 85.4% | Does the Friday deadline apply in Lincoln? |
| Omaha and Council Bluffs | 85.4% | Does the Friday deadline apply in Omaha? |

Supply a UTF-8 JSON array with **2 to 25 pages**, one service and language at a time. Give each entry a distinct `label`, a list of actual place spellings in `places`, and the visible main copy in `text`. Strip menus, footers and general legal text. Keep exceptions, deadlines and fees. Use the ignored `private/` folder for working files. The helper accepts up to 1 MB total, 50,000 characters per page and 20 place spellings per page.

### How the comparison works

The checker folds case, normalizes Unicode and masks each page's supplied place spellings on whole-token boundaries, longest first. For each pair it divides the number of distinct shared four-token phrases by the number in either page. It reports a percentage rounded to one decimal place. Repeated phrases count once. If there are fewer than 24 non-place tokens or 10 distinct phrases, or a place name cannot be matched, it withholds the percentage.

The review labels are editorial heuristics. At 80% overlap the helper highlights shared language. At lower overlap it also checks whether one page contains at least 90% of the other's phrase set. Inspect original passages and numbers. Masking can hide mistakes, punctuation can change meaning, and overlapping text can be legitimate. This does not measure rankings or citations. Never remove a page on the strength of the percentage alone.

The Python tool reads one local file and prints labels, counts and findings. No network connection, uploads, model or API key is needed. Run the tests with `python -B -m unittest discover -s tests -v`.

## From copy review to launch

Once the wording is approved, [check what a crawler can read on a public page](https://aeoinspector.com/for-agencies?utm_source=placement-2021). This optional link identifies the resource. No analysis data is sent with it.

MIT © 2026 Orion CMD LLC.
