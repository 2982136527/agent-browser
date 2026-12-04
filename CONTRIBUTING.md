# 贡献指南（草稿）

## 范围
本仓库当前包含产品层代码骨架：配置加载、LRU 缓存配额、会话 Profile 生命周期、本地 HTTP API 骨架与测试。Chromium/Blink 内核对接属于后续阶段。

## 开发环境
- Python 3.10+（开发验证使用 3.12）。
- 无第三方运行时依赖；标准库 `unittest` 跑测试。

## 运行测试
```
python3 -m unittest discover -s tests -v
```

## 代码约定
- 模块按 `agentbrowser/core`、`agentbrowser/storage`、`agentbrowser/api` 分层。
- 新增配置项同步更新 `config/default.toml` 与 `core/config.py`。
- 缓存 / 会话相关行为必须有对应测试覆盖。
- 内核尚未接入的接口在 API 层返回 `not_implemented` 占位，不要伪造浏览器行为。

## 提交
- 分支：`feature/xxx`、`fix/xxx`。
- PR 描述说明：改动目的、测试结果、关联的设计文档章节。
- 不提交密钥、凭据或运行时 Profile 数据（见 `.gitignore`）。
