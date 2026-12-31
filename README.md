# The Apple Den

Public guides for Brandon Butch’s Discord community. Start with [Server Information](https://the-apple-den.github.io/community/).

| Guide | Read online | Offline copy |
| --- | --- | --- |
| Information | [Server Information](https://the-apple-den.github.io/community/) | [Tagged PDF](https://the-apple-den.github.io/community/pdf/information.pdf) |
| Rules | [Server Rules](https://the-apple-den.github.io/community/rules/) · [Reports and appeals](https://the-apple-den.github.io/community/rules/#rule-9) | [Tagged PDF](https://the-apple-den.github.io/community/pdf/rules.pdf) |
| XP | [XP by Level](https://the-apple-den.github.io/community/xp/) | [Plain text](assets/data/xp-by-level.txt) |

Discord channel links open the server for members. The guides and gallery work without JavaScript.

## [Contributions](https://the-apple-den.github.io/community/contributions/)

The bot cards use the original [AppleUp logo](assets/images/bots/appleup.png) from `appleup.prowebio.com` and the white emblem from the [RaidProtect press kit](https://raidprotect.bot/en/press). Keep these images unmodified in `assets/images/bots/`. Each heading already names the bot, so its logo has an empty text alternative.

| Contribution | Creator | File or website |
| --- | --- | --- |
| [AppleUp](https://the-apple-den.github.io/community/contributions/#appleup) | [Mark](https://discord.com/users/321503780895981569) · `@markwwd` · Discord ID `321503780895981569` | [AppleUp website](https://appleup.app/) |
| [RaidProtect](https://the-apple-den.github.io/community/contributions/#raidprotect) | [Zallom](https://discord.com/users/268108606027726849) · `@Zallom` · Discord ID `268108606027726849` | [RaidProtect website](https://raidprotect.bot/en) |
| [Wishing You an Amazing 27](https://the-apple-den.github.io/community/contributions/#wishing-you-an-amazing-27) | [P L A I D](https://discord.com/users/1274640856074424393) · `@plaid_xenon` · Discord ID `1274640856074424393` | [PNG](https://the-apple-den.github.io/community/assets/contributions/1274640856074424393/wishing-you-an-amazing-27.png) |

Keep original files under `assets/contributions/<Discord ID>/` with a descriptive filename. Give new versions a new filename so existing links keep working. Add an entry to the [gallery](contributions/index.html) and the table above. Include the creator’s preferred credit, a description of the work and a direct file or project link. Check permission to publish the work and attribution before adding it.

## XP by level

Use `/level member` in **#bot-commands** to check your level. Type `?xp` to see the level chart.

[Look up a level and explore all 125 XP totals](https://the-apple-den.github.io/community/xp/) · [Plain text](assets/data/xp-by-level.txt) · [Full-size chart](assets/images/xp-by-level.png)

Each level takes more experience points (XP) than the last. The table shows the total XP needed to earn each role.

| Level | Role | Total XP |
| ---: | --- | ---: |
| 3 | Apple Seed | 475 |
| 10 | Apple Fan | 4,675 |
| 25 | Apple Enthusiast | 42,000 |
| 50 | Apple Genius | 268,375 |
| 75 | Apple President | 835,375 |
| 100 | Apple CEO | 1,899,250 |
| 125 | Apple Chairman | 3,616,250 |

![The XP curve steepens as levels rise. Reaching level 125 takes nearly twice the total XP needed for level 100.](assets/images/xp-by-level.png)

The totals follow [Carl-bot’s leveling formula](https://docs.carl.gg/#/levels).

## Maintaining these guides

GitHub Pages serves this repository as static files. No build step is required. To preview a change, run `python -m http.server 8000 --bind 127.0.0.1` from the repository root and visit [the local site](http://127.0.0.1:8000/).

1. Create a branch from `main`. When Information or Rules wording changes, update the matching tagged PDF in `pdf/`. Keep the main navigation consistent on all four pages and keep public filenames and section IDs stable so existing Discord links continue to work.
2. Compare the wording, roles, dates and destinations with the approved server messages. Check the PDF tags, reading order, bookmarks and links after every export.
3. Test keyboard navigation, phone widths, light and dark themes, the [suggestions section](https://the-apple-den.github.io/community/#get-involved), and [Rule 9](https://the-apple-den.github.io/community/rules/#rule-9). Check XP lookup and milestone links whenever shared styles change.
4. Review the staged files for public release. Keep private exports, moderation settings, credentials and staff notes out of this repository.
5. Open a pull request to `main`. Keep the branch up to date and wait for **Guides and XP** to pass. A maintainer can merge their own passing pull request. After deployment, open the published links and check both downloads.

The shared navigation and page styles live in `assets/site.css`. The guide layout and section navigation use `assets/guides.css` and `assets/guides.js`. The XP lookup reads its values directly from the table in `xp/index.html`.

## Automated checks

Run these checks from the repository root with Node.js 22 or later and Python 3.12. For PDF checks, install `lxml==6.1.1` and `pypdf==6.21.4` in a Python virtual environment.

```sh
python tests/site.py
node --test tests/xp.test.cjs
python tests/guides.py .
```

The **Community checks** workflow runs these tests on pull requests to `main` and pushes to `main`. The PDF checks include the ModMail link in each guide.

Keep the manual checks above. Automated tests cover structure and selected content. A person should still review wording, layout, reading order and screen reader behavior.

## Weekly live check

[Live site check](https://github.com/The-Apple-Den/community/actions/workflows/live-site.yml) runs Mondays at 10:17 UTC. It compares the published guides, PDFs, XP download, scripts, styles and images with the revision of `main` that started the run. If the first attempt fails, it retries once after a minute. This check runs separately from pull request tests so a Pages outage cannot block a repair.

To check a release after Pages finishes publishing, open the workflow, choose **Run workflow** and select `main`. To run locally, use `python tests/site.py --live` from a clean copy of the deployed revision. If a check fails, look for `FAIL` in the job log and compare the run's commit with the latest Pages deployment before changing files.
