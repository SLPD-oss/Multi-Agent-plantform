# Agent Lab 0.6.0-r3 代码解释报告

[scripts/publish.sh](../../scripts/publish.sh) 读取原工作流编号、当前提交及原任务列表，检查主分支历史、Windows 两项结果和标签提交。输出经过格式限制的编号、版本、提交和是否附带同批 Mac 包。失败时仅报告环节、行号，不输出凭据。

[verify.yml](../../.github/workflows/verify.yml) 根据这些输出，以只读制品权限按精确名称下载原文件。检查 ZIP 完整性后生成 SHA256SUMS.txt，发布命令只使用明确列出的文件。通过 [开发指南](../../docs/guides/development.md) 中的补发入口复核，正常提交和补发均不启动 Mac 实机测试。
