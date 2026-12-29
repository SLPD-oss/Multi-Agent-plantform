# Agent Lab 0.6.0-r2 代码解释报告

- [verify.yml](../../.github/workflows/verify.yml) 将源码测试和安装包验收固定到 Windows。主分支正式发行要求两项均成功。写权限只给处理附件的发布任务，Ubuntu 仅处理文件。
- [publish.sh](../../scripts/publish.sh) 接收运行编号。常规发行只取本次 Windows 包。手工补发检查来源仓库、主分支、工作流、发行提交、祖先关系与两项 Windows 成功记录。原批次有通过的 Mac 包时复用。读取原提交的版本和说明，检查 ZIP，生成 SHA256SUMS.txt，拒绝重复标签。
- [macos.yml](../../.github/workflows/macos.yml) 监听上游完成事件，只接受来自本仓库主分支的成功发行推送。按原提交打包，写权限隔离到附件上传任务。仅当发布标签仍指向该提交时才追加 ZIP 与 SHA256SUMS-macOS.txt。
- [package.py](../../desktop/package.py) 保留 Windows 安装、原生窗口与卸载验证。Mac 保留临时签名、解压和签名检查，移除自动打开应用的步骤。

复核时以 [开发指南](../../docs/guides/development.md) 的任务划分为准。普通提交不申请 Mac 运行器，验收范围只记录已确认的设备与现象。
