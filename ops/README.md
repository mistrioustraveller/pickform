# Pickform Daily

[Runs and draft downloads](https://github.com/mistrioustraveller/pickform/actions/workflows/pickform.yml)

The worker runs independently of ChatGPT with Python 3.11 or newer. It promotes only https://pickform.mindmasher.chatgpt.site/ and does not change that site. Open a run to read the report. Download its artifact for four English text files and report.md. The repository and summaries are public. Never put personal information or credentials in drafts.

## Schedule and status

New York hours 03, 09, 15 and 21. Every run refreshes the same daily draft for each channel, using an 18-day rotation. A delayed run outside its intended hour skips sending. Manual runs, pushes and reruns are draft only. The check reads the public guide HTML, affiliate tags and disclosure. It does not visit Amazon or measure sales. Run `python3 ops/pickform.py --test` locally for offline checks.

Facebook Groups requires manual review of the destination, its current rules and pending posts. TikTok produces a script only. Do not repost a guide used in the previous seven days or publish twice on the same platform in one day. The existing ChatGPT schedule is independent. Disable overlapping senders before enabling any direct integrations. GitHub may pause scheduled runs on inactive public repositories. Check the run history regularly.

## Optional integrations

Use repository Settings → Secrets and variables → Actions. Store private values only under Secrets. Leave publishing disabled where you have no approved access. Review each new destination and check its moderation queue first.

* YouTube Community at 15:00 requires a Google project approved for the [posts pilot](https://developers.google.com/youtube/data/reference/rest/v3/posts/insert), channel authorization and OAuth secrets YT_CLIENT, YT_SECRET and YT_REFRESH. The channel ID is fixed in the worker. Only after confirming these and disabling the other sender, set variable YT_ENABLED to true. Clear it to stop. Scheduled or recent posts can block delivery.
* One Discourse site at 09:00 can be configured only when automated self-promotion is explicitly allowed. Use a narrowly scoped account key in FORUM_KEY. Set variables FORUM_USER, FORUM_ORIGIN (HTTPS without trailing slash), FORUM_CATEGORY (numeric), RULES_URL (same origin) and RULES_SHA256 (digest of the reviewed rules response). Set FORUM_GUIDES last to a comma-separated list of permitted guide slugs without spaces. Empty it to stop. If the rules change, review them again. Do not enable on moderated queues where pending items cannot be checked. The worker does not search for or register accounts. Never share a forum key with a different domain.
* No approval, login or credentials are bundled. After an ambiguous error check the destination before retrying. A generated draft does not mean delivery.

To stop the entire worker, use Actions → Pickform Daily → Disable workflow.
