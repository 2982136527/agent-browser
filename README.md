# agent-browser

轻量、低磁盘占用、便于 AI Agent 程序化调用的开源浏览器雏形。

> 定位：研究 / 工程起点仓库。当前为骨架阶段，提供架构设计、目录结构、Agent 接口规划、存储生命周期方案、裁剪清单，以及可运行的产品层 Python 代码骨架与测试；不包含可直接编译运行的浏览器二进制。

## 目标

- **Agent 优先**：对外提供稳定的自动化调用接口（导航、DOM 查询/操作、脚本执行、截图、存储清理、会话销毁）。
- **低磁盘占用**：缓存与站点存储设硬配额、LRU 淘汰；临时 Profile 用完即销毁；非必要数据默认不落盘。
- **低资源、快启动**：裁剪冗余后台服务与组件，无头（headless）模式优先；界面极简或可选。
- **AI 不内置**：浏览器本身不绑定大模型；AI 能力由外部 Agent 通过接口配合完成。
- **开源协作**：欢迎围绕接口、存储治理、构建脚本、测试用例、适配层提交贡献。

## 选型说明

基底方向：**Chromium / Blink 分叉裁剪**。

理由：
- CDP（Chrome DevTools Protocol）、Playwright、Puppeteer 等自动化工具链成熟，Agent 驱动与页面兼容最稳。
- 磁盘增长的关键不在引擎内核，而在**缓存配额、站点存储回收、临时 Profile 生命周期**——这些在产品层设计落地。
- Chromium 底子偏重，需要持续裁剪 Google 服务、冗余后台、扩展框架和非必要媒体组件；上游合并需要长期维护。

备选（不在当前起点采用）：
- WebKit：代码精简、轻量潜力大，但自动化生态弱、协议需自研，适合极致轻量的嵌入式 / 轻量 Linux 场景。
- 自研最小引擎：仅适合引擎研究型仓库；DOM / CSS / JS / 渲染需从零实现，不承担产品化目标。

## 目录结构

```
agent-browser/
├── README.md
├── CONTRIBUTING.md
├── requirements.txt
├── docs/
│   ├── architecture.md         # 总体架构与进程 / 会话模型
│   ├── storage-lifecycle.md     # 缓存、站点存储、临时 Profile 回收方案
│   ├── agent-api.md             # Agent 调用接口设计（导航 / DOM / 存储 / 会话）
│   ├── chromium-cutlist.md      # Chromium 裁剪清单（服务、组件、资源）
│   └── chromium-build-and-cut.md # 源码获取、裁剪执行、GN 配置、基线与回归
├── config/
│   └── default.toml             # 默认配置：缓存配额、存储上限、会话行为
├── agentbrowser/
│   ├── core/config.py           # 配置加载
│   ├── storage/cache.py          # 字节配额 LRU 缓存记账与淘汰
│   ├── storage/session.py        # 临时 Profile 生命周期与存储清理
│   └── api/server.py             # 本地 HTTP API 骨架
├── scripts/
│   └── cleanup-profile.sh      # 临时 Profile 清理参考脚本
└── tests/                      # unittest：缓存、会话、HTTP API
```

## 存储治理要点（解决 Chrome 磁盘膨胀）

Agent 长时间运行 Chrome 时，磁盘占用主要来自：HTTP 磁盘缓存、Code Cache / GPUCache / Media Cache、Service Worker 站点存储、多 Profile 与残留会话。

本项目目标：
1. **缓存硬配额**：HTTP / 代码 / GPU 缓存固定大小上限，LRU 自动淘汰，不允许无限增长。
2. **站点存储隔离可回收**：每个会话的 IndexedDB / localStorage / Service Worker 存储单独记账；会话结束可整体释放；接口支持主动清空站点数据。
3. **临时 Profile 短生命周期**：每次 Agent 任务生成临时配置，任务结束销毁，不保留历史残留。
4. **默认不持久化非必要数据**：浏览历史、媒体缓存、会话缓存按需开关；纯自动化场景默认不落盘。

## 代码现状（Python 骨架，标准库无第三方依赖）

### 运行测试
```
python3 -m unittest discover -s tests -v
```

### 启动本地 API（可选）
```
python3 -m agentbrowser.api.server 8765
# 健康检查: GET http://127.0.0.1:8765/api/health
```

## 后续步骤

1. 拉取 Chromium / Blink 源码，按裁剪清单移除冗余组件（步骤见 docs/chromium-build-and-cut.md）。
2. 把内核渲染 / 脚本执行 / 截图能力接入 `api/server.py` 占位处理器。
3. 缓存配额、站点存储回收、临时 Profile 销毁已在产品层落地；对接内核真实缓存目录。
4. 无头构建与资源占用基线测试（磁盘、内存、启动时间）。

## 许可证

待仓库代码落地后选定开源许可证（候选：Apache-2.0 / MIT / BSD-2-Clause）。
