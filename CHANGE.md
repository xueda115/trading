# CHANGE.md

这个文件用于持续记录本项目的重要修改。后续每次我帮你改动时，我都会继续往这里追加。

## 2026-04-11

### TradingAgents Web Console overhaul
- 重做 `server/main.py` 中的单页 Web Console，整体从偏 demo 的页面风格调整为更像投研工作台的结构。
- 将页面主流程重构为 `Validate → Run → Review`，强调先校验标的、再执行分析、最后按阶段阅读结果。
- 优化整体视觉系统：更新深色终端风配色、卡片层次、按钮样式、tab 状态、数字字体表现和信息密度。
- 改善移动端布局与响应式行为，让输入区、顶部摘要区、阶段卡片在窄屏下更易读。

### Symbol validation and company metadata
- 新增股票代码校验接口 `/symbol/validate`。
- 接入 `yfinance` 获取标的基础信息与行情快照。
- 支持展示：ticker、公司名、市场、交易所、板块、行业、币种、最新价、涨跌幅、时间戳。
- 在前端增加校验前禁止运行分析的交互，避免错误 ticker 直接进入研究流程。

### Backend response enrichment
- 扩展 `/run` 返回结构，使前端不再依赖零散字段拼装页面。
- 新增/强化以下返回块：
  - `request`
  - `symbol`
  - `run_meta`
  - `decision_summary`
  - `stages`
  - `workflow`
  - `dataflows`
  - `node_outputs`
  - `trace`
  - `final_state`
  - `error`
- 补充运行元信息，如当前阶段、trace 步数、启用分析师数量、模型/provider 摘要等。

### Stage-oriented investor reading experience
- 将研究结果改造成按阶段阅读的工作流，而不是单纯原始输出堆叠。
- 新增阶段定义与聚合逻辑，包括：
  - 标的确认
  - 市场与信息采集
  - 研究辩论
  - 风险讨论
  - 组合决策
- 为每个阶段提供结构化摘要、角色输出归类、trace 关联信息。
- 将阶段 highlights 升级为更适合投资者阅读的三类卡片：`结论 / 驱动 / 风险`。
- 阶段明细支持展开查看完整角色输出，兼顾扫读和深读。

### Decision summary and terminal-style hero
- 顶部 symbol 区改造成更像投研终端的 header。
- 新增 `Market snapshot` 区块，显示价格与涨跌状态，并用语义颜色区分 up/down/flat。
- 新增 terminal context 区块，展示 Exchange / Sector / Market / Timestamp。
- 将决策区升级为 recommendation bar：
  - 明确展示 BUY / HOLD / SELL / RUNNING / ERROR 状态
  - 增加 confidence pill
  - 展示 Time horizon / Current stage / Analyst coverage 等摘要信息
- 强化顶部结论区的信息优先级，使用户先看标的、再看建议、再看支撑理由与风险。

### Frontend rendering cleanup
- 重构前端渲染逻辑，增加更清晰的渲染函数，包括：
  - `renderSymbolCard(...)`
  - `renderDecisionList(...)`
  - `renderStages(...)`
  - `renderAgents(...)`
  - `renderDataflows(...)`
  - `renderTrace(...)`
  - `renderRecommendation(...)`
  - `renderSummary(...)`
- 改善空状态、运行中状态、失败状态和重置状态的界面反馈。
- 修复过一次前端脚本中的字符串语法错误，恢复页面正常执行。

### Runtime / local verification fixes
- 修正本地运行时环境变量加载问题，避免 `/run` 因回退到 `/data` 而触发权限错误。
- 确认 `.env` 中项目目录与缓存目录指向本地可写路径。
- 完成以下联调验证：
  - `/health`
  - `/symbol/validate`
  - `/run`
- 实测确认真实 `/run` 返回可以驱动新的顶部 symbol header 和 recommendation bar 正常渲染。

---

## 2026-04-12

### Exchange-specific ticker guidance
- 为 A 股 ticker 校验增加市场识别提示，覆盖上海主板、深圳主板、创业板、科创板等常见代码模式。
- 在后端增加 Yahoo 兼容 symbol 规范化逻辑，例如将 `.SH` 自动映射为 `.SS`，并对未带后缀的 A 股代码补出推荐格式。
- 当数据源返回空壳 metadata 时，不再误判为有效标的，而是明确返回错误和建议格式。
- 在前端 symbol 校验区域增加显式提示，告诉用户当前代码属于哪个市场、推荐使用什么 symbol 格式，以及当前实际使用的 normalized symbol。
- 已验证示例包括：`600356.sh → 600356.SS`、`300750 → 300750.SZ`、`688041 → 688041.SS`、`000001.SZ`。

---

## 2026-04-12

### AkShare enhancement design approved
- 新增正式设计稿 `docs/superpowers/specs/2026-04-12-akshare-enhanced-a-share-research-design.md`，明确 Yahoo 继续作为主流程主信息源，AkShare 作为 A 股增强与交叉验证层。
- 设计确认：第一版不新增独立 analyst，而是增强 `Market Analyst` 与 `Fundamentals Analyst`，分别吸收交易结构信号与机构/公司补充信息。
- 设计确认：新增 `/stock/{ticker}` 二级详情页与 `POST /stock/profile` 接口，用于展示基础资料、资金流、大宗交易、机构信息与双源校验结果。
- 约束明确：当 AkShare 不可用时，主流程仍可依赖 Yahoo 继续运行；详情页和前端需显式展示 enhancement unavailable / source mismatch 等状态。

---

## 2026-04-12

### AkShare enhancement implemented
- 在 `vendor/TradingAgents/tradingagents/agents/utils/akshare_data_tools.py` 新增 AkShare 工具封装，包括：板块上下文、资金流、大宗交易、机构/股东信息，并在 `agent_utils.py` 中导出。
- 增强 `Market Analyst` 与 `Fundamentals Analyst`：前者现在可调用 AkShare 的板块、资金流、大宗交易信号；后者可调用板块上下文和机构/公司补充信息，不新增独立 analyst。
- 更新 `vendor/TradingAgents/tradingagents/graph/trading_graph.py`，将 AkShare 工具注册到 market / fundamentals tool nodes，使其真正进入主分析图。
- 在 `server/main.py` 增加 A 股增强 helper，包括 A 股识别、AkShare 安全调用、Yahoo/AkShare quote crosscheck、market context shaping。
- 扩展 `/run` 返回结构，新增 `symbol_sources` 与 `market_context`，明确展示：Yahoo 为主行情源、A 股是否启用 AkShare 增强、quote crosscheck 状态、市场类型、板块、概念等信息。
- 新增 `POST /stock/profile` 接口，返回结构化股票详情，包括：基础资料、行情快照、双源校验、板块上下文、资金流、大宗交易、股东/机构信息、风险提示。
- 新增 `GET /stock/{ticker}` 二级详情页，前端会自动调用 `/stock/profile` 并展示概览、双源校验、资金流、大宗交易、机构信息和研究影响摘要。
- 主工作台 symbol 卡新增详情页入口，并在前端显式展示主行情源、A 股增强状态、quote crosscheck 状态、A 股 market context / concept 信息。
- 降级策略已接入：当 AkShare 某些接口不可用时，主流程仍可继续运行，详情页和 profile API 会通过 `risk_flags` / 状态字段显式提示 unavailable 或 mismatch，而不是静默丢失。

---

---

## 2026-04-13

### History search ticker normalization fix
- 修复历史记录页按 normalized symbol 查询时可能查不到结果的问题，例如运行时保存的是 `300750`，用户在历史页输入 `300750.SZ` 时现在也能命中同一条记录。
- 后端 `_search_history(...)` 现在会同时匹配原始 `ticker` 与 `normalized_symbol`，避免 history 页面展示值和实际检索键不一致。
- 新增对应回归测试，覆盖 normalized ticker 变体检索场景。

## 2026-04-13

### Research flow panel persistence fix
- 修复点击“开始研究”后研究流程区看起来消失的问题：根因是 `/run/start` 返回的实时进度 seed 只包含精简版 `stages`，首次轮询会把前端完整阶段卡片替换掉。
- 现在将异步运行初始 `stages` 结构补齐为与最终 `/run` 响应一致的前端可渲染形状，包含 `order`、`title`、`active_roles`、`details` 等字段。
- 新增回归测试，确保实时轮询阶段数据继续满足研究流程面板的渲染契约，避免再次出现“研究流程板块不见了”的现象。

## 2026-04-13

### Realtime progress and run history
- 将 `server/main.py` 中的运行进度从“初始种子 + 最终完成”升级为基于 graph event 的实时阶段推进，轮询 `/run/status/{task_id}` 时可以看到阶段随执行过程更新。
- 为运行结果新增本地持久化目录 `data/run_history/`，每次分析完成后会保存完整 payload，同时维护轻量索引，便于后续按条件检索。
- 新增历史查询接口 `GET /history/search?ticker=...&date=...`，支持按 ticker + date 检索同日多次研究结果，并按创建时间倒序返回。
- 新增历史详情接口 `GET /history/{history_id}/payload`，可直接读取某次已保存运行的完整结果，不必重新执行 agent。
- 新增历史记录页面 `GET /history` 和历史详情页面 `GET /history/{history_id}`，支持从主研究台进入历史检索与只读回看流程。

## 2026-04-14

### Homepage status strip and localized error polish
- 首页“当前进度”区域新增顶部关键状态栏，统一展示研究阶段、当前状态、分析视角和置信度，并由前端实时联动更新。
- 新增 5 步横向 progress stepper，用于直观显示标的确认、信息采集、研究辩论、风险讨论、组合决策的推进状态。
- 将标的基础信息从旧的网格指标改为紧凑 `fact pills`，压缩为交易所 / 行业 / 板块 / 币种标签组，减少视觉跳动并提升终端感。
- 新增前端 `formatNumber(...)` 与 `formatTimestamp(...)` helper，统一价格、涨跌幅、耗时与时间字段的展示格式。
- 将运行失败态替换为中文可折叠错误面板：优先展示用户可理解的中文原因，同时保留“展开技术详情”查看原始报错。
- 失败时现在保留在“研究流程”面板内展示错误，不再自动跳到 raw payload 视图，便于直接定位问题。

## 2026-04-14

### Homepage terminal UI redesign
- 将首页顶部从状态条堆叠改为真正的主导航，`历史记录 / 查看历史研究` 现在作为明确可点击入口固定在顶部主导航中，不再伪装成普通状态 chip。
- 将左侧输入区压缩为更像 command rail 的结构，减少解释性文案，保留 ticker、日期、分析视角、高级设置和主 CTA 的清晰层级。
- 重构右上 overview 区的骨架与样式，对 symbol name、summary、recommendation subline、final rationale、meta cells/source chips 增加稳定展示高度与行数约束，降低空态/加载后抖动。
- 精简研究流程工作区的空态说明与 tab 层级，让首页更像专业投研终端而不是 demo 页面，同时不改变现有 history / realtime progress 路由契约。

## 追加规则
- 后续每次修改，按日期追加新小节。
- 每节尽量写清楚：改了什么、影响哪里、用户能看到什么变化。
- 如果只是小修复，也单独记录，方便回溯。
