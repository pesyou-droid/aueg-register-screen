# AÜG Register Screen｜德国劳务派遣许可名录筛查

[English](#english) · [中文](#中文)

## English

Independent, open-source, read-only German temporary agency permit-register screening for individuals, compliance professionals, LLM agents, personal assistants and agent harnesses. Not affiliated with the Bundesagentur für Arbeit or any employer.

## What it does

Queries the official BA public register using the same public data feed loaded by its website. Compares full legal name and optionally street, postcode, city and country. Supports single and CSV batch checks. All matching happens locally: the supplier list is not sent to BA or another paid lookup provider. JSON output includes status, candidates, timestamp, HTTP Last-Modified, source, snapshot SHA-256 and record count.

**A match is not a legal approval; absence is not evidence of illegality.** Read the [legal context](skills/aueg-register-screen/references/legal-context.md). The source is not a documented stable API; failures, schema changes and unverified freshness are reported, not converted into “not found”.

## 1. Agent skill / plugin (preferred)

A portable Agent Plugins manifest is at `plugin.json`; the Agent Skill is at `skills/aueg-register-screen/SKILL.md`. Install/import that directory using your agent's skill or plugin mechanism. The skill uses MCP first when configured, then its scripts, otherwise the official live site. A host without those capabilities must report its limitations. The skill is not a server hosting service.

## 2. CLI — Python 3.10+, no third-party packages

```sh
python3 skills/aueg-register-screen/scripts/screen.py --name "Example Staffing GmbH" --street "Example Street 1" --postal-code "12345" --city "Example City" --country "Deutschland"
python3 skills/aueg-register-screen/scripts/screen.py --csv suppliers.csv
```

CSV headers: `name,street,postal_code,city,country`. Only name is required. (Examples are fictional.) Output is JSON to stdout; source failures return exit 2. Keep any supplier files and results private. The public feed is downloaded once per invocation and not saved by the tool.

## 3. Model Context Protocol (MCP) — local stdio

Install the official Python MCP SDK in a virtual environment:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-mcp.txt
.venv/bin/python skills/aueg-register-screen/scripts/mcp_server.py
```

Configure any MCP client supporting local stdio, using its own config format. For clients using the common `mcpServers` structure:

```json
{
  "mcpServers": {
    "aueg-register-screen": {
      "command": "/absolute/path/to/aueg-register-screen/.venv/bin/python",
      "args": ["/absolute/path/to/aueg-register-screen/skills/aueg-register-screen/scripts/mcp_server.py"]
    }
  }
}
```

Tools: `screen_supplier(name, street?, postal_code?, city?, country?)` and `screen_suppliers(suppliers)`. Agent harnesses without MCP can call the CLI or import `screen_many` from the scripts directory. No proprietary model or key required. No hosted MCP endpoint is provided.

## Evidence and risk controls

| Status | Meaning |
|---|---|
| listed_name_address_match | one exact full name and complete address hit; preliminary only |
| identity_unverified / address_mismatch | verify legal identity and address |
| possible_match | candidate, not confirmation |
| not_found | missing from the accessed list, not proof of no permit |
| source_freshness_unverified / source_unavailable | data uncertainty; never infer a negative |

The default prudent recommendation for new arrangements requiring a permit is to hold contract execution and deployment until unresolved status is verified. For a confirmed match, separately verify current licence, scope and legal entity; authority confirmation is needed if unresolved. Genuine outsourced services and statutory exemptions need separate analysis.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

No actual supplier data, copied register contents, credentials, or internal work material is included. Only matched records are returned; do not commit outputs or CSVs. The source remains under its own applicable terms. The MIT licence covers this project's original code and documentation, not third-party register content.

## Source

- [Official BA public permit-holder list](https://www.spitzenverbaende.arbeitsagentur.de/)
- [German AÜG](https://www.gesetze-im-internet.de/a_g/)

Version 0.1.0; use at your own discretion. Contributions welcome via issues and pull requests.


---

## 中文

**德国劳务派遣许可名录筛查**是面向合规从业者、个人助理、LLM 智能体及 Agent Harness 的独立、开源、只读筛查项目。与德国联邦就业局（Bundesagentur für Arbeit，BA）及任何雇主均无隶属关系。

### 功能与适用范围

- 查询德国联邦就业局公开发布的劳务派遣许可证持有人名录（Arbeitnehmerüberlassung）。
- 按签约法人全称及可选地址（街道门牌、邮编、城市、国家）检索；支持单家及 CSV 批量筛查。
- 使用官网页面自身加载的公开数据源，每次运行只下载一次；所有待筛查企业名称及地址均在本地匹配，不上传给第三方付费查询服务。
- 返回 JSON：筛查状态、候选记录、查询时间、HTTP Last-Modified、来源链接、数据快照 SHA-256、记录总数等证据。
- **名录匹配不等于法定许可状态确认；未找到不等于违法。** 数据接口是官网实现细节，并非有稳定性承诺的公开 API；访问失败、结构变更、数据新鲜度存疑时不得输出虚假的否定结论。

进一步阅读：[中英双语法律背景与风险控制](skills/aueg-register-screen/references/legal-context.md)。

### 1. Agent Skill / 插件（优先）

从 `plugin.json` 导入 Agent Plugins 清单，或把 `skills/aueg-register-screen/` 作为可移植技能安装到支持 Agent Skill 的宿主中。可用时优先通过 MCP，再使用本地脚本，最后才使用官网网页实时检索。如果宿主不具备相应能力，应如实报告限制。项目本身不提供托管服务器。

### 2. CLI 命令行 — Python 3.10+，无需第三方依赖

```sh
python3 skills/aueg-register-screen/scripts/screen.py --name "Example Staffing GmbH" --street "Example Street 1" --postal-code "12345" --city "Example City" --country "Deutschland"
python3 skills/aueg-register-screen/scripts/screen.py --csv suppliers.csv
```

CSV 表头：`name,street,postal_code,city,country`，仅 `name` 必填。示例均为虚构。结果以 JSON 写到标准输出；数据源失败时退出码为 2。请妥善保管企业名单及查询结果。工具不保存完整官网数据。

### 3. MCP（Model Context Protocol）— 本地 stdio

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-mcp.txt
.venv/bin/python skills/aueg-register-screen/scripts/mcp_server.py
```

在支持本地 stdio 的 MCP 客户端中配置（按宿主要求调整格式、解释器及绝对路径）：

```json
{
  "mcpServers": {
    "aueg-register-screen": {
      "command": "/absolute/path/to/aueg-register-screen/.venv/bin/python",
      "args": ["/absolute/path/to/aueg-register-screen/skills/aueg-register-screen/scripts/mcp_server.py"]
    }
  }
}
```

工具：`screen_supplier(name, street?, postal_code?, city?, country?)`、`screen_suppliers(suppliers)`。不支持 MCP 的 Agent Harness 可调用 CLI 或从 scripts 目录导入 `screen_many`。不需要特定 LLM 或专有密钥；暂无托管 MCP 地址。

### 4. 结果判读及风险建议

| 状态 | 含义 |
|---|---|
| `listed_name_address_match` | 完整名称及地址唯一匹配；仅初步证据 |
| `identity_unverified` / `address_mismatch` | 法人身份或地址有待进一步核实 |
| `possible_match` | 仅候选记录，不能视为已确认 |
| `not_found` | 本次获取的名录中未查到；不证明无许可证 |
| `source_freshness_unverified` / `source_unavailable` | 来源存在不确定性；不能判为无许可 |

如属于依法需要许可证的劳务派遣，而且关键证据尚不能核实，建议暂缓新合同执行及工人入场，等待核实。应另行核对有效许可证、适用范围及签约主体，必要时向主管就业局取得确认。真正独立的劳务外包与法定例外需另行分析。对已存在的业务关系，不应凭名录自动终止合同，而应进行专业法律合规评估。

### 5. 测试、隐私与开源

```sh
python3 -m unittest discover -s tests -v
```

仓库不包含真实业务供应商资料、整份名录副本、账号密码或任何内部工作资料。仅返回匹配结果，不要把 CSV 或查询结果提交到公开仓库。官网数据受自身适用条款约束，MIT 许可证仅涵盖本项目原创代码及文档，不代表取得第三方名录数据的再许可。

### 官方来源

- [德国联邦就业局公开许可证名录](https://www.spitzenverbaende.arbeitsagentur.de/)
- [德国劳务派遣法（AÜG）](https://www.gesetze-im-internet.de/a_g/)

当前版本：0.1.0。欢迎通过 Issues 和 Pull Requests 贡献。工具提供风险筛查信息，不替代主管机关确认或专业法律判断。

## Glama

Listed on [Glama MCP servers](https://glama.ai/mcp/servers/pesyou-droid/aueg-register-screen) — browse its tools, check its quality score, and test it online with the [MCP Inspector](https://glama.ai/mcp/inspector).
