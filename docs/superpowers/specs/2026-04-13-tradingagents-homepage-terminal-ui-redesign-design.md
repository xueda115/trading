# 2026-04-13 TradingAgents Homepage Terminal UI Redesign Design

## Context
当前首页已经具备研究、校验、进度、历史能力，但整体仍然偏“功能原型页”：
- history 入口存在但不够显眼，用户在首页不容易把它识别成主导航入口
- 顶部关键区块在空态、校验后、运行后会因文本长度与信息量变化而出现高度跳动
- 文案密度过高，说明文字过多，降低专业感与高级感
- 视觉层级还不够像专业投研终端，仍然保留较强的 demo / AI 生成感

本次 redesign 目标不是新增功能，而是在保留现有能力与路由结构的前提下，把首页改造成更像专业研究终端的工作台。

## Goals
1. 让首页更像专业投研终端，而不是 demo 页面
2. 让 `历史记录` 成为首页明确可见的主导航入口
3. 让顶部关键卡片在数据加载前后保持更稳定的骨架与比例
4. 明显减少无必要的说明文字，提升信息密度与高级感
5. 保持现有研究、历史、实时进度能力不回退

## Non-Goals
- 本轮不重构 `/history` 页面本身的信息架构
- 本轮不引入前端框架或拆分 `server/main.py`
- 本轮不改后端核心接口行为
- 本轮不新增复杂动画或装饰性视觉特效

## Scope
仅修改 `server/main.py` 中首页 `INDEX_HTML` 相关内容：
- 顶部导航与结构布局
- 首页主要卡片层级
- CSS 颜色、排版、间距、骨架稳定性
- 必要的少量文案压缩
- 与 UI 骨架直接相关的极少量前端渲染逻辑

## Design Direction
采用“终端化 + 克制 + 稳定骨架”的方向：
- 更深、更干净的蓝黑 / 石墨底色
- 更少的装饰和更少的解释性文案
- 更明确的导航、命令面板、总览区、工作区分层
- BUY / SELL / HOLD 只作为克制的语义强调，不做大面积铺色
- 核心卡片以稳定骨架和信息对齐塑造高级感

## Proposed Homepage Structure

### 1. Top Navigation Bar
把当前顶部区域重构成真正的主导航条，而不是状态条堆叠。

包含：
- 品牌：TradingAgents 研究台
- 主导航入口：`历史记录`
- 服务状态
- 当前工作模式 / 流程状态摘要

要求：
- `历史记录` 必须是明确的一眼可见导航按钮，而不是次级 chip
- 顶部信息数量收敛，避免当前 pill 过多导致视觉噪音
- 状态信息仍保留，但让位于导航与主任务

### 2. Left Command Rail
左侧继续承担输入与控制功能，但要更像 command rail：
- 股票代码
- 分析日期
- 分析视角选择
- 高级设置（默认折叠）
- 一个主 CTA：开始研究

要求：
- 删除过长解释句，只保留短标题 + 一行辅助说明
- 强化主 CTA 层级，弱化次要按钮
- 让“先校验、再运行”的流程更清楚，但不靠长文解释

### 3. Right-Top Overview Zone
右上总览区作为首页核心：
- 左侧：标的、名称、市场、价格、涨跌、来源
- 右侧：建议、置信度、当前阶段、关键理由

要求：
- 这块必须具备稳定骨架，避免加载后明显跳高或塌陷
- 空态和加载后状态在结构上尽量一致
- 动态文本区域使用最小高度或行数约束
- 数据字段以标签和短句呈现，减少段落说明

### 4. Right-Bottom Research Workspace
保留当前研究流程工作区，但视觉上更精炼：
- 按阶段
- 按角色
- 数据流
- 执行跟踪
- 原始载荷

要求：
- tab 区域更干净、更像专业工作台
- 说明文案减少
- 空态说明保留必要引导，但不再大段铺陈

## Visual System

### Color
- 背景：更深的蓝黑 / 石墨黑
- 面板：低对比深灰蓝
- 边框：极轻冷灰
- 高光：少量冷白 / 金属金
- 语义色：
  - BUY → 克制绿色
  - SELL → 克制红色
  - HOLD / RUNNING → 琥珀色

要求：
- 降低颜色种类
- 强调“少而准”的语义色
- 尽量通过层级、留白、边框、字重获得高级感，而不是靠彩色块面

### Typography
- 标题保留有限的 display 风格，但收缩使用范围
- 正文统一为更克制的 sans
- 数字 / ticker / 状态码继续使用 monospace 或 tabular numeric 呈现
- 避免过多区域同时争抢视觉注意力

## Copy Strategy
本轮要显著删字。

原则：
- 长解释句改为短标签 + 短辅助句
- 空态不要写大段“教学文案”
- 用户已能从布局理解的内容，不再重复解释
- 高级设置默认折叠并弱化存在感
- 顶部关键区只保留结论、状态、阶段、理由

## Layout Stability Requirements
这是本轮必须解决的问题之一。

### Stable Blocks
以下动态区域需要稳定骨架：
- symbol name
- symbol summary
- recommendation subline
- final rationale
- meta cells / source chips

### Required Treatment
- 对关键动态文本块增加 `min-height`
- 对较长文本增加 2–3 行约束或稳定展示高度
- 对 meta 格子设置稳定的最小高度和对齐方式
- 空态与有数据态尽量共用同一布局骨架
- 顶部 overview 区不应因单段文案变长而明显破坏整体比例

## History Entry Requirements
首页必须解决“找不到 history 入口”的感知问题。

要求：
- `历史记录` 入口保留在首页顶部主导航条
- 文案必须直白明确，不得再伪装成状态 chip
- 点击后进入 `/history`
- 视觉上应明显区别于普通状态标签

## Implementation Notes
- 继续保持单文件交付模型：`server/main.py`
- 优先通过 HTML/CSS 结构与样式解决问题
- 仅在必要时调整少量 JS 渲染文案或骨架类名
- 不改变现有 `/history`、`/run`、`/run/start`、`/run/status/{task_id}` 路由契约

## Verification Plan
必须验证：
1. 首页能明显看到并点击 `历史记录` 入口
2. 顶部 overview 区在空态 / 校验后 / 运行后骨架更稳定
3. 首页整体文案明显变少
4. 现有 history / realtime progress 相关测试不回退
5. 若可运行本地页面，需做一次实际页面检查确认视觉层级改善

## Suggested Follow-up Plan Scope
后续 implementation plan 应聚焦为单一 UI redesign 子任务，不扩散到 history 子页或后端重构。
