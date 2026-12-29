#!/usr/bin/env bash
# 仅在 GitHub 发布任务使用，仓库令牌由该任务注入。手工补发与正常发行都取同一批次原件。
set -euo pipefail
[[ "$SOURCE_RUN" =~ ^[1-9][0-9]*$ ]]
repo="$GITHUB_REPOSITORY"
sha="$GITHUB_SHA"
if [[ "$GITHUB_EVENT_NAME" == workflow_dispatch ]]; then
  # 限制为本仓库主分支的发行提交。拒绝 PR、其他工作流、未验收或不在主分支历史中的构建。
  run=$(gh api "repos/$repo/actions/runs/$SOURCE_RUN")
  sha=$(jq -er --arg repo "$repo" '
    select(.event == "push" and .head_branch == "main" and .head_repository.full_name == $repo
           and .path == ".github/workflows/verify.yml" and .status == "completed"
           and (.head_commit.message | startswith("release: "))) | .head_sha' <<<"$run")
  [[ "$sha" =~ ^[0-9a-f]{40}$ ]]
  git merge-base --is-ancestor "$sha" "$GITHUB_SHA"
  jobs=$(gh api "repos/$repo/actions/runs/$SOURCE_RUN/jobs")
  # 原矩阵的任务名带系统后缀，新版的单平台任务使用固定名称。
  jq -e '
    [.jobs[] | select(.conclusion=="success") | .name] |
    (index("verify (windows-latest)") or index("verify")) and
    (index("desktop (windows-latest)") or index("desktop"))' <<<"$jobs" >/dev/null
else
  [[ "$GITHUB_EVENT_NAME" == push && "$SOURCE_RUN" == "$GITHUB_RUN_ID" ]]
fi

# 只读取原提交的版本和说明，不执行旧提交中的代码。发行时不覆盖已有标签和附件。
version=$(git show "$sha:pyproject.toml" | python3 -c 'import sys,tomllib; print(tomllib.load(sys.stdin.buffer)["project"]["version"])')
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
if git show-ref --verify --quiet "refs/tags/v$version"; then
  echo "发行标签 v$version 已存在，停止以免混用不同提交" >&2
  exit 1
fi
git show "$sha:reports/$version/release.md" > "$RUNNER_TEMP/notes.md"
test -s "$RUNNER_TEMP/notes.md"
mkdir -p "$RUNNER_TEMP/installer"
cd "$RUNNER_TEMP/installer"
win="AgentLab-$version-Windows-x64.zip"
mac="AgentLab-$version-macOS-arm64.zip"
gh run download "$SOURCE_RUN" --repo "$repo" --name desktop-windows-latest
packages=("$win")
# 旧流程已有 Mac 包时一同收录，新版由单独的后台工作流追加 Mac 包。
if [[ "$GITHUB_EVENT_NAME" == workflow_dispatch ]] &&
   jq -e 'any(.jobs[]; .name=="desktop (macos-15)" and .conclusion=="success")' <<<"$jobs" >/dev/null; then
  gh run download "$SOURCE_RUN" --repo "$repo" --name desktop-macos-15
  packages+=("$mac")
fi
for file in "${packages[@]}"; do unzip -tq "$file"; done
sha256sum "${packages[@]}" > SHA256SUMS.txt
gh release create "v$version" --repo "$repo" --target "$sha" --title "Agent Lab v$version · 桌面安装版" \
  --notes-file "$RUNNER_TEMP/notes.md" "${packages[@]}" SHA256SUMS.txt
