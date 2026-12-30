# BountyProof

**A perfect score can pay $0.** BountyProof is a personal rules agent for freelancers who use coding assistants. It checks a public offer, shows the source lines behind each claim and decides when to stop before a coding task begins.

## Try it in a minute

Use Python 3.12 or newer. The running service uses only the standard library.

    python3 server.py

Open http://127.0.0.1:8080 in a browser. Start with **Perfect score, tiny prize**. The advertised pool is $10,000, first place is $50 and even the dollar currency needs checking. Try **Private proof** for a hard stop. Compare **Fixed contract** to see a conditional gross, acceptance tests and a draft Codex brief. The live clock matters. Once the example deadline passes the decision changes. Save JSON to inspect the evidence and SHA-256 of the analyzed text. Stop the service with Ctrl+C.

## How it works

1. Read English public text or one GitHub issue. Reject redirects, pull requests, identity mismatches and oversized responses.
2. Extract tasks and terms, retaining line numbers. Separate the prize pool, award candidates and conditional individual gross. Never divide a pool by the winner count or convert tokens to dollars.
3. Stop on closed issues, expired deadlines, suspected submission charges, AI exclusions and sensitive-data requests. Flag unclear eligibility, uncertain values and missing terms for clarification.
4. Draft a local-only brief with evidence references. No LLM, automatic posting, payment or code execution. A passing offer still needs human approval.

The app never follows links in a listing. No user input enters a shell. Quotes are untrusted and displayed as text. Enter public data only. JSON exports contain those quotes. The service does not persist input history. The hash covers the trimmed pasted text or the issue title, newline and body. It identifies content and does not authenticate a sponsor. English regexes can misread negation, multi-line terms, ranges and obfuscated requests. Check the original before committing.

## Fly.io Sprites 2

Use a private Sprite and an administrator-approved **custom API** connector. Configure https://api.github.com as the base, with a non-secret User-Agent. Grant only the intended Sprite access. No GitHub OAuth, bearer credential or account access is needed. If policy controls are available, restrict the path and method at the connector too. The application enforces GET for /repos/python/cpython/issues/100000 in Sprite mode. This application limit does not restrict other software on the same Sprite.

    python3 server.py --sprite

Keep port 8080 private. Use a private tunnel or the Sprite console. The adapter calls sprite-env connectors find with the BP_CONNECTOR alias (default github-public-bountyproof), then checks the authorized connections list if needed. When discovery cannot identify the alias, an operator may configure BP_GATEWAY_BASE privately with the dashboard's custom API gateway base, omitting the sample endpoint suffix. Never commit the URL. A restricted result stops discovery. Only a validated sprite.internal custom API base is accepted. Sprite mode never falls back to direct GitHub. The local mode without --sprite uses an anonymous direct GET for public URLs and labels it separately.

With the Sprite service running, run this once inside the Sprite.

    python3 verify_gateway.py

The check first verifies Sprite mode, requests the one allowed issue and emits a compact receipt without issue body, headers or connector address. It fails closed on mismatches. For a UI check, choose GitHub in the case menu and press Audit. Successful lookups are cached in memory for 15 minutes and marked on replay. Failures trigger a one-minute cooldown. In Sprite mode only the five bundled fixtures and one fixed URL are accepted. Issue quotes are suppressed. No arbitrary pasted input is accepted there. The Sprite demo limits POST bodies to 4096 bytes and allows 60 audit attempts per rolling minute across the process. The limit resets on restart and does not protect static routes. Before public use add edge request limits and confirm the demo budget.

## Verification

    python3 -m unittest -v
    python3 integration.py

The second command exercises five local HTTP cases and regenerates example.json. Optional Node DOM contract test runs with node ui-test.cjs. Optional Chromium and Playwright check runs with python3 smoke.py. See TESTS.md. The service verified CPython issue 100000 through the custom API connector on 2026-12-30. See receipt.json. The demo presents a local walkthrough and labels its replay of the captured gateway response.

[Fly connector documentation](https://docs.fly.io/sprites/sprites-2/connectors) · [MIT license](LICENSE)
