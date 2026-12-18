<div align="center">
  <img src="Xingjian/plugins/xingjian/assets/star.svg" width="76" alt="星笺标志">
  <h1>星笺 · Xingjian</h1>
  <p><strong>在一张星图里找回项目进度，让下一次 Codex 会话接着做。</strong></p>
  <p>Local project memory for Codex · Windows desktop &amp; MCP plugin</p>
  <p><a href="https://github.com/rox-pnq/Xingjian/releases/download/v1.2.1/Xingjian-1.2.1-x64.msi"><strong>下载 Windows 安装版</strong></a>　·　<a href="https://github.com/rox-pnq/Xingjian/releases/download/v1.2.1/Xingjian-1.2.1-portable.zip">便携版</a>　·　<a href="https://github.com/rox-pnq/Xingjian/releases/download/v1.2.1/Xingjian-Codex-plugin-1.0.0.zip">Codex 插件</a>　·　<a href="https://github.com/rox-pnq/Xingjian/releases/latest">最新发布</a></p>
</div>

> **来源与致谢**　星笺参考了 **Yuuyuko-uu** 制作的 [《星汐》](https://github.com/Yuuyuko-uu/dsh-xingxi)，借鉴了星图、记忆卡与历史整理的设计思路。感谢原作者。两个项目分别维护。

![星笺桌面版，五个演示项目组成星图，右侧展示冬季星空观测计划](docs/screenshots/map.png)

<p align="center"><sub>实际软件截图 · 5 个虚构项目 · 52 张演示卡片 · 全部截图使用隔离测试库</sub></p>

[安装](#install)　/　[第一张卡片](#first)　/　[拾星与补星](#capture)　/　[接入 Codex](#codex)　/　[共用资料库](#vault)　/　[备份与回退](#backup)　/　[常见问题](#faq)　/　[English](#english)

<a id="install"></a>
## 我该下载哪个？

| 想做什么 | 下载 | 需要准备 |
| --- | --- | --- |
| 在 Windows 上浏览、编辑记忆，整理本机会话 | [安装版 MSI · 1.2.1](https://github.com/rox-pnq/Xingjian/releases/download/v1.2.1/Xingjian-1.2.1-x64.msi) | Windows 10/11 x64、.NET Framework 4.8、Edge WebView2 运行时 |
| 放在自选文件夹里使用，免安装 | [便携版 ZIP · 1.2.1](https://github.com/rox-pnq/Xingjian/releases/download/v1.2.1/Xingjian-1.2.1-portable.zip) | 同上，解压目录要可写 |
| 在 Codex 对话里用自然语言保存、检索记忆 | [插件 ZIP · 1.0.0](https://github.com/rox-pnq/Xingjian/releases/download/v1.2.1/Xingjian-Codex-plugin-1.0.0.zip) | 支持本地插件市场的 Codex CLI、Python 3.10 或更新版本 |

**第一次用，建议先装桌面版。** 它自带 Python，可以单独使用。要让 Codex 直接读取桌面里的卡片，再按下文安装插件并指定同一个资料库。只需要对话功能的用户可以直接[安装插件](#codex)。

### 安装桌面版

1. 从上表选一个桌面版本。升级前先做[完整备份](#backup)，关闭「跟随 Codex 启动」，右键托盘图标退出旧版。
2. **安装版**双击 MSI，完成后从桌面或开始菜单打开「星笺」。**便携版**把 ZIP 完整解压到固定目录，打开其中的 `Xingjian` 文件夹，双击 `星笺.exe`。保留同目录里的运行时和其他文件。
3. 第一次看到「还没有记忆」是正常现象。先创建一张卡片，或选择一条本地 Codex 会话进行整理。

<details>
<summary>可选 · 核对下载文件的 SHA-256</summary>

Windows 包未做代码签名。在下载目录打开 PowerShell，执行下面的命令，将结果与发布页的 [SHA256SUMS.txt](https://github.com/rox-pnq/Xingjian/releases/download/v1.2.1/SHA256SUMS.txt) 中同名文件逐位比较。便携版或插件请替换文件名。若不一致，请停止安装并重新下载。

```powershell
Get-FileHash .\Xingjian-1.2.1-x64.msi -Algorithm SHA256
```
</details>

<a id="first"></a>
## 试一次从记录到找回

点击右上角 **新建记忆**，或按 `Ctrl + N`。用下面的示例填一张卡，勾选「置顶到恢复摘要」，点击 **保存记忆**。

| 字段 | 示例 |
| --- | --- |
| 项目 | 星空观测 |
| 标题 | 冬季星空观测计划 |
| 类型 / 状态 | 项目 / 进行中 |
| 内容 | 已完成观测点踩线和器材校准。下一步对照月相表，选择第二次拍摄时间。 |
| 标签 | 星野摄影，观测计划 |

按 `Ctrl + F` 搜索「月相表」。点开结果，确认右侧能看到下一步安排。清空搜索，切换顶部视图，看看同一条记录在不同位置怎样呈现。

| 记忆卡 · 按主题浏览 | 时间线 · 按日期回顾 |
| :---: | :---: |
| [![记忆卡列表](docs/screenshots/cards.png)](docs/screenshots/cards.png) | [![按日期排列的时间线](docs/screenshots/timeline.png)](docs/screenshots/timeline.png) |

在 **星图** 中拖动旋转、滚轮缩放，点左下角项目名筛选，点星点查看详情。连线表示同一项目或标签相似，不能据此判断任务依赖关系。

<a id="capture"></a>
## 把一条 Codex 会话整理成记忆

如果你已经在本机 Codex 完成过对话，可以直接用桌面版的 **拾星**。这一步按本地规则摘录，无需安装 MCP 插件。

| ① 指定来源和保存位置 | ② 检查即将写入的摘录 |
| :---: | :---: |
| [![选择拾星会话，指定保存项目](docs/screenshots/choose.png)](docs/screenshots/choose.png) | [![拾星预览，展示预计新增的日志](docs/screenshots/preview.png)](docs/screenshots/preview.png) |

1. 点击左上角 **选择会话**。确认会话名和时间。上方的「Codex 会话」决定读哪段聊天，下方的「保存到项目」决定卡片归到哪里。可以输入新项目名，也可以把多段对话归到同一个项目。
2. 点击 **使用此会话**。星笺会记住选择，切换 Codex 窗口不会自动改掉它。
3. 点 **预览**，检查新增数量和内容。预览不会写入或推进进度，最多展示最近 30 条，**展示数量不等于实际写入上限**。
4. 关闭预览，确认后点 **拾星**。它会检查整条会话中已完成的对话，跳过已经摘录或归档过的记录。打开新增的「待核实」日志，核对原意并修正遗漏。
5. 同一会话有新回复后点 **补星**，从上次进度继续。若要重新检查早期内容，再用「拾星」。

> 桌面拾星依赖本机 Codex 会话索引和消息格式。未答完的轮次、已归档的会话，或缺少正式回复标记的旧记录可能无法提取。敏感信息过滤也可能遗漏，请先核对来源。

<a id="codex"></a>
## 在 Codex 中保存和找回记忆

### 1 · 准备插件

将 [插件 ZIP](https://github.com/rox-pnq/Xingjian/releases/download/v1.2.1/Xingjian-Codex-plugin-1.0.0.zip) 完整解压到固定的可写目录。进入能看到 `install.py` 和 `安装星笺.cmd` 的 **Xingjian** 文件夹。在地址栏输入 `powershell` 并回车，检查依赖。

```powershell
python --version
codex --version
codex plugin --help
```

若找不到命令，先安装对应工具并重新打开终端。请保留 `.agents`、`.codex-plugin` 等目录，安装后也不要随意移动这个文件夹。

<a id="vault"></a>
### 2 · 选择资料库，再安装一次

**只使用插件**　双击 `安装星笺.cmd`，或执行下方命令。默认会在插件目录旁创建 `Xingjian-Data`。

```powershell
python -I -B .\install.py
```

**桌面版和插件一起用**　跳过上面的默认安装。先在桌面版点 **问号 → 资料库文件夹**，复制含有 `memory.sqlite3` 的文件夹地址。回到插件目录的 PowerShell，运行下面两行，按提示粘贴文件夹路径，不要附加数据库文件名。

```powershell
$vault = Read-Host "请粘贴星笺资料库文件夹的完整路径"
python -I -B .\install.py --vault "$vault"
```

资料库应放在插件源码目录之外。桌面安装版默认用 `%LOCALAPPDATA%\Xingjian\Data`，便携版默认用程序旁的 `Data`。若已改过位置，以「资料库文件夹」实际打开的位置为准。

<details>
<summary>已经在用插件，想让桌面版读取原来的资料库？</summary>

先分别备份两边的资料库，右键托盘图标退出星笺。将插件资料库的完整目录路径单独写在一行，保存为 UTF-8 文本，不加引号。目录中必须已有 `memory.sqlite3`。

- 安装版将文件保存到 `%USERPROFILE%\.xingjian\资料库位置.txt`，必要时先创建 `.xingjian` 文件夹。
- 便携版将 `资料库位置.txt` 放在 `星笺.exe` 旁。

重新打开星笺，用「资料库文件夹」核对路径。切换路径不会合并两份资料。如果两边都有卡片，可先导出所需卡片的交接 JSON，再在目标库里预览导入。
</details>

### 3 · 验证连接

安装提示已启用后，打开 Codex **新会话**。如果桌面版里已保存示例卡，可以这样问：

> 用星笺查找「星空观测」里的「冬季星空观测计划」，告诉我下一步。先不要执行。

如果能读出「对照月相表」，说明两端读到了同一条卡片。以后可以按需要直接说：

| 目的 | 可以发给 Codex 的话 |
| --- | --- |
| 保存进度 | 用星笺把本次确认的拍摄计划、已完成事项和下一步保存到「星空观测」。 |
| 接续工作 | 读取星笺里「星空观测」的最新进度，区分已确认和待核实内容。 |
| 增量整理 | 星笺补星，只保存上次记录之后的新决定，已有内容不要重复写。 |

桌面端按规则摘录所选会话。在对话中要求 Codex 整理时，由模型根据当前上下文提炼。新会话要主动请求读取，星笺不会预先把所有聊天载入每个窗口。

<a id="backup"></a>
## 日常管理与备份

<table>
<tr><td width="42%"><a href="docs/screenshots/settings.png"><img src="docs/screenshots/settings.png" alt="帮助面板中的跟随启动、导出与备份入口"></a></td>
<td valign="top">
<h4>右上角问号 · 桌面设置</h4>
<p><strong>跟随 Codex 启动</strong> 默认关闭。开启后，Windows 登录时启动本地检测程序，检测到 Codex 桌面版后星笺静默进入托盘。关闭主窗口只会收起，完全退出请右键托盘图标。</p>
<p><strong>交接 JSON</strong> 用于分享当前筛选的卡片，导出前确认数量。<strong>导出 Markdown</strong> 适合阅读。</p>
<p><strong>完整备份</strong> 包含全部历史版本和归档。请保存在私人位置。恢复时在空资料库中点击「导入存档」，先看预览，再确认。</p>
</td></tr>
</table>

- **改错了一张卡**　打开卡片 → 版本 → 选择旧版 → 恢复此版本。恢复会新增一个版本，原历史仍保留。
- **找回归档卡**　打开搜索旁的筛选器，选择「仅看已归档」，选中卡片后取消归档。
- **更换电脑**　先做完整备份。新机恢复后核对项目、卡片和历史，再决定是否清理旧设备。

> **隐私提示**　资料库、导出和备份均为本地明文。用 Codex 查询时，返回内容会进入当前模型上下文。不要保存密钥、口令或令牌，也不要把自己的 Data 文件夹、会话日志或真实截图发到公开 Issue。

<a id="faq"></a>
## 常见问题

| 现象 | 可以先检查 |
| --- | --- |
| 桌面端有卡，Codex 搜不到 | 对照两端资料库目录，清除筛选，检查卡片是否归档。若已装过同名插件，请参考[插件维护说明](Xingjian/使用说明.md)处理旧市场。 |
| 会话列表为空 | 在本机 Codex 完成一次对话，确认会话未归档，再重新选择。自定义会话目录可能无法被桌面端识别。 |
| 补星是灰色的 | 确认选中的是原来的会话，并先完成一次拾星。 |
| 插件安装后没有反应 | 新开 Codex 会话，必要时重启。运行 `codex mcp get xingjian --json`，确认服务已启用。不要直接公开包含本机路径的输出。 |
| 窗口关闭后挂件还在 | 右键挂件可隐藏或退出。卸载前先关闭「跟随 Codex 启动」并退出程序。 |

<a id="english"></a>
## English quick start

Xingjian stores project notes, decisions and revision history locally. Its memory map, cards and history workflow draw inspiration from [Xingxi by Yuuyuko-uu](https://github.com/Yuuyuko-uu/dsh-xingxi).

1. Download the [Windows x64 MSI or portable ZIP](https://github.com/rox-pnq/Xingjian/releases/latest). Install the MSI or extract the entire ZIP and run `星笺.exe`. The UI is in Chinese.
2. To use the optional MCP plugin, extract the plugin ZIP and open the folder containing `install.py`. With Python 3.10+ and Codex CLI installed, run `python -I -B install.py`. To share an existing desktop vault, add `--vault "PATH_TO_VAULT"` during installation.
3. Start a new Codex chat and ask it to read a saved project through Xingjian. Vaults and backups are plaintext. Keep them private.

<details>
<summary>开发者 · Build and test</summary>

Use Windows x64, .NET Framework 4.8 and the Edge WebView2 runtime. Save [Python 3.13.12 embedded x64](https://www.python.org/ftp/python/3.13.12/python-3.13.12-embed-amd64.zip) as `Xingjian-Desktop/build/python.zip` and [Microsoft.Web.WebView2 1.0.2739.15](https://www.nuget.org/api/v2/package/Microsoft.Web.WebView2/1.0.2739.15) as `Xingjian-Desktop/build/webview2.zip`. The build checks both SHA-256 digests.

Run from the repository root. The second test command creates the synthetic session fixture for the desktop UI test.

```powershell
python -B -m unittest discover -s Xingjian/tests
python -B Xingjian-Desktop/test_harvest.py
python Xingjian-Desktop/build.py
& ".\Xingjian-Desktop\app\星笺.exe" --test
```

For packaging, use a clean app directory and Python 3.12 x64 to run `python Xingjian-Desktop/package.py`. Never package a personal vault.

</details>

[桌面版说明](Xingjian-Desktop/使用说明.txt) · [插件文档](Xingjian/使用说明.md) · [问题反馈](https://github.com/rox-pnq/Xingjian/issues) · [MIT 许可](LICENSE)

星笺代码使用 MIT 许可。[星汐](https://github.com/Yuuyuko-uu/dsh-xingxi) 适用[原项目许可](https://github.com/Yuuyuko-uu/dsh-xingxi/blob/HEAD/LICENSE)。发行包内 Python 和 Microsoft WebView2 组件的许可及声明随包提供。
