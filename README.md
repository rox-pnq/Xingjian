# 星笺 · Xingjian

> **来源与致谢**　星笺参考了 [星汐（Yuuyuko-uu / dsh-xingxi）](https://github.com/Yuuyuko-uu/dsh-xingxi) 的星图、记忆卡与历史整理设计。感谢原作者 **Yuuyuko-uu**。星笺面向 Codex 提供 MCP 工具、Windows 桌面挂件和本地会话摘录。星笺与星汐分别维护。
>
> Design credit goes to [Xingxi by Yuuyuko-uu](https://github.com/Yuuyuko-uu/dsh-xingxi) for its memory map, cards and history workflow.

[Windows x64 安装包](https://github.com/rox-pnq/Xingjian/releases/download/v1.2.1/Xingjian-1.2.1-x64.msi) · [便携版](https://github.com/rox-pnq/Xingjian/releases/download/v1.2.1/Xingjian-1.2.1-portable.zip) · [发布说明与校验值](https://github.com/rox-pnq/Xingjian/releases/tag/v1.2.1) · [MIT](LICENSE)

星笺把项目进度、决定和偏好保存为本地记忆卡。新会话可以按项目检索卡片，查看历史版本，或从星图回到上次的进度。

Xingjian is a local project memory for Codex. Search and restore versioned cards through MCP, or explore them in a Windows desktop app. The desktop app can extract notes from a selected local conversation without calling a model.

## 开始使用 · Quick start

- [Codex 插件](Xingjian/使用说明.md) 需要 Python 3.10+ 和 Codex CLI。在仓库根目录运行 `python Xingjian/install.py`。安装时会生成本机配置。
- [Windows 桌面版](Xingjian-Desktop/使用说明.txt) 支持星图、拾星、补星和托盘挂件。右键挂件可以开启「跟随 Codex 启动」。默认关闭，开启后 Windows 登录时会启动本地检测程序。
- Run `python Xingjian/install.py` with Python 3.10+ and Codex CLI. To share the plugin vault with a portable desktop build, run the plugin first to initialize its database, then build with `--bind`.

## Windows x64 build

Use the .NET Framework 4.8 compiler and the Edge WebView2 runtime. Save these two archives in `Xingjian-Desktop/build/`. The build checks both SHA-256 digests before extracting them.

| File | Source |
| --- | --- |
| python.zip | [Python 3.13.12 embeddable x64](https://www.python.org/ftp/python/3.13.12/python-3.13.12-embed-amd64.zip) |
| webview2.zip | [Microsoft.Web.WebView2 1.0.2739.15](https://www.nuget.org/api/v2/package/Microsoft.Web.WebView2/1.0.2739.15) |

Run `python Xingjian-Desktop/build.py`. The executable is `Xingjian-Desktop/app/星笺.exe`. Use `--test` on that executable for the isolated UI test.

## Tests

```sh
python -B -m unittest discover -s Xingjian/tests
python -B Xingjian-Desktop/test_harvest.py
```

## Privacy and attribution

记忆库、备份和导出文件是本地明文。拾星前请预览。请勿提交自己的资料库、会话记录或生成的配置文件。

Keep vaults, backups, session logs and machine settings private. Review extracted notes before saving them.

星笺代码使用 [MIT 许可](LICENSE)。星汐适用[原项目许可](https://github.com/Yuuyuko-uu/dsh-xingxi/blob/HEAD/LICENSE)。发行包内 Python 和 Microsoft WebView2 组件各自的许可及声明随包提供。请使用 Python 3.12 x64 运行 `python Xingjian-Desktop/package.py` 生成安装包和便携包。打包前请使用干净的 app 目录。
