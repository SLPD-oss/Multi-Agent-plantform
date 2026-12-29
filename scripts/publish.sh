#!/usr/bin/env bash
# 仅在 GitHub 发布任务使用，仓库令牌由该任务注入。手工补发与正常发行都取同一批次原件。
set -euo pipefail
# 在检查摘要保留失败阶段。即使下载不到运行器日志，也能在对应步骤定位原因。
stage=来源检查
trap 'echo "::error::发布准备失败 · $stage · 第 $LINENO 行"' ERR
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
  stage=Windows验收记录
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
stage=版本与标签核对
version=$(git show "$sha:pyproject.toml" | python3 -c 'import sys,tomllib; print(tomllib.load(sys.stdin.buffer)["project"]["version"])')
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
if git show-ref --verify --quiet "refs/tags/v$version"; then
  # 补发时允许复用事先固定的同源标签，但永不移动标签、替换发行或覆盖同名文件。
  [[ "$(git rev-parse "refs/tags/v$version^{commit}")" == "$sha" ]]
fi
git show "$sha:reports/$version/release.md" > "$RUNNER_TEMP/notes.md"
test -s "$RUNNER_TEMP/notes.md"
# 运行编号与版本都已严格校验。后续下载只接受指定任务产出的制品。
mac=false
if [[ "$GITHUB_EVENT_NAME" == workflow_dispatch ]] &&
   jq -e 'any(.jobs[]; .name=="desktop (macos-15)" and .conclusion=="success")' <<<"$jobs" >/dev/null; then
  mac=true
fi
printf 'source=%s\nsha=%s\nversion=%s\nmac=%s\n' "$SOURCE_RUN" "$sha" "$version" "$mac" >> "$GITHUB_OUTPUT"
