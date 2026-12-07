#!/usr/bin/env bash
set -eu -o pipefail

# GitHub can disable schedules after 60 days of public repository inactivity.
# Keep a real, HTTPS-verified release receipt only when the default branch is aging.
receipt_due() {
  local stamp now
  stamp="$(git show -s --format=%ct HEAD)"
  now="$(date -u +%s)"
  if (( now - stamp >= 35 * 86400 )); then echo true; else echo false; fi
}

if [[ "${1:-}" == --due ]]; then
  receipt_due
  exit 0
fi
if [[ "$(receipt_due)" != true ]]; then
  echo "Recent default-branch activity. No release receipt commit needed."
  exit 0
fi

git check-ref-format --branch "$DEFAULT_BRANCH" >/dev/null
for id in "$CONTROL_RUN" "$CONTROL_ATTEMPT" "$GITHUB_RUN_ID"; do
  if [[ ! "$id" =~ ^[0-9]{1,20}$ ]]; then echo "Invalid workflow identifier." >&2; exit 1; fi
done
if [[ "$GITHUB_REPOSITORY" != MuseumofOne/museum-narratives || "$SITE_URL" != https://* ]]; then
  echo "Unexpected Museum Narratives publisher or site." >&2
  exit 1
fi

initial_head="$(git rev-parse HEAD)"
receipt=published-release.json
if [[ -L "$receipt" ]]; then echo "Unexpected receipt symlink." >&2; exit 1; fi
jq -n --arg site "$SITE_URL" --arg run "$CONTROL_RUN" --arg attempt "$CONTROL_ATTEMPT" \
  --arg deployment "https://github.com/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID" \
  --arg verified "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" \
  '{site:$site,control_run:$run,control_attempt:$attempt,deployment:$deployment,verified_at:$verified}' > "$receipt"
git add -- "$receipt"
git -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
  commit --only --message 'Record the verified Museum Narratives Pages release' -- "$receipt"
if git push origin "HEAD:refs/heads/$DEFAULT_BRANCH"; then exit 0; fi

# Another writer may have updated main after checkout. Preserve that commit;
# its activity already keeps the public schedule enabled.
git fetch --no-tags origin "refs/heads/$DEFAULT_BRANCH"
if [[ "$(git rev-parse FETCH_HEAD)" != "$initial_head" ]]; then
  echo "The default branch advanced concurrently. Leaving the newer branch intact."
  exit 0
fi
echo "Could not record the verified deployment on the public default branch." >&2
exit 1
