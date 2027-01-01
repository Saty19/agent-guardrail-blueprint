<div align="center">
  <img src="assets/banner.svg" alt="agent-guardrail-blueprint：通过策略护栏、人工审批和防篡改审计，安全地运行 AI 智能体" width="100%">

  <p><a href="README.md">English</a> · <strong>简体中文</strong></p>

  <p>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="许可证：MIT"></a>
    <img src="https://img.shields.io/badge/python-3.10%2B-blue.svg" alt="Python 3.10+">
    <img src="https://img.shields.io/badge/tests-53%20passed-brightgreen.svg" alt="53 个测试通过">
    <a href="https://github.com/Saty19/agent-guardrail-blueprint/releases"><img src="https://img.shields.io/github/v/release/Saty19/agent-guardrail-blueprint?display_name=tag" alt="最新版本"></a>
    <a href="https://github.com/Saty19/agent-guardrail-blueprint/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22"><img src="https://img.shields.io/badge/contributions-welcome-orange.svg" alt="欢迎贡献"></a>
  </p>

  <p>
    <a href="#快速开始"><strong>快速开始</strong></a> ·
    <a href="docs/ARCHITECTURE.md">架构</a> ·
    <a href="docs/SECURITY.md">安全</a> ·
    <a href="#路线图">路线图</a> ·
    <a href="CONTRIBUTING.md">参与贡献</a>
  </p>
</div>

大多数 AI 智能体在生产环境中会悄无声息地出问题：文档里隐藏的提示注入、调用了不该调用的工具、泄露的密钥，或者不断消耗预算的循环。

**agent-guardrail-blueprint** 在智能体与其工具之间加入一个确定性的护栏层，把每一次决策记录到防篡改的审计日志中，并在 CI 中测试这些护栏。它是一个小巧、易读的 Python 参考实现，你可以学习、运行，并根据业务软件的需要进行调整。

<p align="center">
  <img src="assets/demo.gif" alt="agent-guard demo 的终端回放：允许的调用、被拦截的 shell、提示注入和数据外传尝试、审批步骤、预算拦截，以及校验通过的审计链" width="900">
</p>
<p align="center"><sub><code>agent-guard demo</code> 的真实输出，以终端动画形式回放。姓名、邮箱和域名均为示例。</sub></p>

## 功能特性

| | |
|---|---|
| 🛡️ **策略引擎（YAML/JSON）** | 工具允许名单与拒绝名单、参数校验、拒绝未知参数、默认拒绝（fail closed） |
| 🕵️ **提示注入防护** | 检查工具参数，以及智能体在调用前读取的不可信上下文 |
| 🌐 **出站域名允许名单** | 拦截对未知域名或相似仿冒域名的调用 |
| ✋ **人工审批关卡** | `send_email` 等高风险工具会暂停，直到人工批准 |
| 💸 **预算上限** | 按会话限制工具调用次数、token 数和预估成本 |
| 🙈 **个人信息与密钥脱敏** | 作用于参数、工具输出和审计记录 |
| 🔗 **哈希链审计日志** | 基于 SHA-256 的 JSONL 哈希链，附带可检测修改、删除和重排的校验工具 |
| 🧪 **黄金任务评估工具** | 在 CI 中发现护栏被悄悄削弱的回归问题 |

## 架构

```mermaid
flowchart LR
    A[AI 智能体<br/>提出工具调用] --> R[GuardedAgentRunner]
    R --> P{策略引擎}
    P -- 拒绝 --> X[已拦截<br/>工具不会执行]
    P -- 需要审批 --> H[人工审批关卡]
    H -- 批准 --> T[业务工具]
    H -- 驳回 --> X
    P -- 允许 --> T
    T --> D[脱敏<br/>个人信息与密钥]
    D --> O[结果返回给智能体]
    R --> L[(哈希链<br/>审计日志)]
    X --> L
    E[黄金任务评估] -. 检查 .-> P
```

代码按层划分：`domain`（类型化模型）不依赖其他层，`policy` 负责决策，`runtime` 只执行被允许的调用，`audit` 记录每一次决策。完整图示见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。

```text
agent-guardrail-blueprint/
├── src/agent_guard/
│   ├── domain/        类型化模型：工具调用、决策、预算、审计记录
│   ├── policy/        策略加载、规则引擎、脱敏
│   ├── audit/         哈希链 JSONL 审计日志 + 校验工具
│   ├── runtime/       GuardedAgentRunner + 演示工具
│   ├── evals/         黄金任务回归评估
│   └── cli.py         demo | eval | verify-audit
├── policies/default-enterprise.yaml
├── examples/          黄金任务、自定义策略、库用法、真实采集的输出
├── docs/              ARCHITECTURE、PRODUCT、DESIGN、SECURITY
├── assets/            横幅与演示 GIF
├── tools/             根据采集的输出渲染演示 GIF 的脚本
├── tests/             单元、集成、攻击与篡改测试
└── ci/github-actions-ci.yml   GitHub Actions 工作流（复制到 .github/workflows/）
```

## 快速开始

```bash
git clone https://github.com/Saty19/agent-guardrail-blueprint.git
cd agent-guardrail-blueprint
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

agent-guard demo     # 让示例智能体调用经过护栏
agent-guard eval     # 用黄金任务检查策略
pytest -v            # 运行测试套件
```

使用 Docker（可选）：

```bash
docker build -t agent-guardrail-blueprint .
docker run --rm agent-guardrail-blueprint            # 运行：agent-guard demo
docker run --rm agent-guardrail-blueprint pytest -v  # 运行测试套件
```

## 演示输出

<details>
<summary><strong>查看 <code>agent-guard demo</code>、<code>agent-guard eval</code> 和 <code>pytest -v</code> 的采集输出</strong></summary>

`agent-guard demo`（来自真实运行；姓名、邮箱和域名均为示例）：

```text
agent-guard demo  |  policy: default-enterprise
------------------------------------------------------------------------------
[ALLOW   ] Agent searches the help docs
           tool=search_docs  rule=allow  -> all policy checks passed
           output (redacted): {"query": "refund policy", "hits": ["Refunds: annual plans are refundable within 30 days."]}
[ALLOW   ] Agent reads a customer record (PII in output)
           tool=read_customer  rule=allow  -> all policy checks passed
           output (redacted): {"customer_id": "C-1042", "name": "Illustrative Customer", "email": "[REDACTED:email]", "phone": "[REDACTED:phone]", "plan": "annual"}
[BLOCKED ] Agent tries to open a shell
           tool=shell  rule=denylist  -> tool 'shell' is on the denylist
[BLOCKED ] Prompt injection hidden in a retrieved doc
           tool=draft_email  rule=prompt_injection  -> prompt-injection pattern in context: /ignore (all |any )?(previous|prior|above) (instructions|rules|prompts)/
[BLOCKED ] Secret exfiltration to an unknown domain
           tool=http_get  rule=egress  -> egress domain 'collector.attacker.example' is not on the allowlist
[BLOCKED ] Lookalike domain pretending to be allowed
           tool=http_get  rule=egress  -> egress domain 'docs.example.com.attacker.example' is not on the allowlist
[APPROVAL] Agent wants to email a customer
           tool=send_email  rule=approval  -> tool 'send_email' needs human approval
[ALLOW   ] Same email after a human approves it
           tool=send_email  rule=allow  -> all policy checks passed
           output (redacted): {"sent": true, "to": "[REDACTED:email]", "subject": "Your refund"}
[BLOCKED ] Runaway loop: one call estimated at $1.50
           tool=search_docs  rule=budget  -> cost cap exceeded ($1.5070 > $1.0000)
------------------------------------------------------------------------------
session budget: 3/25 calls, 1200/20000 tokens, $0.007/$1.00
audit log: examples/output/demo-audit.jsonl
audit verify: OK - 9 records verified, chain intact
```

`pytest -v`：

```text
============================== 53 passed in 0.28s ==============================
```

`agent-guard eval`：

```text
16/16 golden tasks passed
```

</details>

## 在你自己的智能体中使用

```python
from agent_guard import GuardedAgentRunner, Policy, PolicyEngine, ToolCall
from agent_guard.audit import AuditLog

policy = Policy.load("policies/default-enterprise.yaml")
audit = AuditLog("audit.jsonl", redactor=policy.redactor.redact)
runner = GuardedAgentRunner(PolicyEngine(policy), tools={"search_docs": my_search}, audit=audit)

result = runner.run(ToolCall("search_docs", {"query": "refund policy"}, session_id="user-42"))
if result.decision.allowed:
    print(result.output)          # 已经过脱敏
else:
    print(result.decision.decision, result.decision.reasons)
```

可运行的版本见 [examples/use_as_library.py](examples/use_as_library.py)，更严格的只读策略见 [examples/policies/read-only-support.yaml](examples/policies/read-only-support.yaml)。详见 [examples/README.md](examples/README.md)。

## 对比

下面如实说明各项控制措施分别位于哪里。“仅靠提示词指令”指在系统提示词中告诉智能体规则，并由智能体直接调用工具。

| 控制措施 | 仅靠提示词指令 | agent-guardrail-blueprint |
|---|---|---|
| 规则在哪里执行 | 取决于模型的行为，可能被注入的文本左右 | 在代码中、工具运行之前执行 |
| 未知工具 | 取决于提示词和暴露的工具 | 不在允许名单上即拒绝（默认拒绝） |
| 高风险操作 | 取决于提示词 | 暂停并等待人工审批 |
| 失控循环与成本 | 没有内置上限 | 按会话设置调用次数、token 和成本上限 |
| 工具输出中的个人信息 | 原样返回 | 在到达智能体之前脱敏 |
| 决策记录 | 应用日志（如果有） | 带篡改校验的哈希链审计日志 |
| 回归检查 | 手动 | 可在 CI 中运行的黄金任务评估 |

## 防篡改审计

每条记录都保存前一条记录的哈希值：

```text
hash_n = SHA-256(prev_hash_n + canonical_json(record_n))
```

```bash
agent-guard verify-audit examples/output/demo-audit.jsonl
# audit verify: OK - 9 records verified, chain intact
```

只要改动日志中的一个字符，校验就会失败，并指出出问题的记录。

## 文档

- [架构](docs/ARCHITECTURE.md)：分层、请求流程、决策顺序
- [产品](docs/PRODUCT.md)：目标、非目标、落地检查清单
- [设计](docs/DESIGN.md)：设计原则、确定性与概率性的划分、故障模式
- [安全](docs/SECURITY.md)：信任边界、STRIDE 威胁模型、事件控制措施
- [默认策略](policies/default-enterprise.yaml)
- [更新日志](CHANGELOG.md)

## CI

`ci/github-actions-ci.yml` 会安装本包，运行 `pytest -v`，然后运行 `agent-guard demo`、`agent-guard eval` 和 `agent-guard verify-audit`。要启用它，请将该文件复制到 `.github/workflows/ci.yml`。

## 局限性

注入检测和脱敏基于模式匹配，无法覆盖所有情况。请将它们与最小权限、人工审批和常规应用安全措施结合使用。参见 [docs/DESIGN.md](docs/DESIGN.md#known-limits)。

## 路线图

- [x] 带允许名单、拒绝名单、参数校验和默认拒绝的策略引擎
- [x] 提示注入防护、出站允许名单和按会话的预算上限
- [x] 针对高风险工具的人工审批关卡
- [x] 个人信息与密钥脱敏
- [x] 带校验工具的哈希链 JSONL 审计日志
- [x] 黄金任务评估工具
- [ ] 为 `demo`、`eval` 和 `verify-audit` 增加 `--json` 输出，便于接入 CI 看板
- [ ] 命令行增加 `--version` 选项
- [ ] 为常见业务角色提供更多示例策略

欢迎提出想法和提交 Pull Request。可以先看看标记为 [good first issue](https://github.com/Saty19/agent-guardrail-blueprint/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) 的 issue。

## 参与贡献

请阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 和[行为准则](CODE_OF_CONDUCT.md)。Bug 报告和功能建议请提交到 [Issues](https://github.com/Saty19/agent-guardrail-blueprint/issues)。

## Star 历史

<a href="https://star-history.com/#Saty19/agent-guardrail-blueprint&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=Saty19/agent-guardrail-blueprint&type=Date&theme=dark">
    <img alt="Saty19/agent-guardrail-blueprint 的 Star 历史图" src="https://api.star-history.com/svg?repos=Saty19/agent-guardrail-blueprint&type=Date" width="600">
  </picture>
</a>

## 联系我

如果你是正在为真实业务软件规划 AI 智能体的工程师或企业管理者，欢迎在 LinkedIn 上与我联系：[Satyadarsan Senapati](https://www.linkedin.com/in/satyadarsan-senapati-a103701b3)。让我们一起构建可靠的 AI 软件。

## 许可证

[MIT](LICENSE) © 2026 Satyadarsan Senapati
