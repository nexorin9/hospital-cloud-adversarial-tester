# Hospital Cloud Adversarial Tester

医院云端对抗性测试平台：用红队思维模拟「云账号误封/恶意冻结」极端场景，验证 HIS 紧急响应流程漏洞并生成整改清单。

## 目标岗位

- **信息科（红队主导）**：主导对抗性测试，发现系统漏洞
- **医务部（风险阈值确认）**：确认业务中断风险的容忍度
- **医保办（合规核查）**：核查业务连续性合规要求

## 触发场景

当云厂商出现以下极端情况时，验证医院 HIS 紧急响应流程是否存在漏洞：

1. 云账号被误封/恶意冻结
2. 核心服务中断超过 RTO 阈值
3. 网络分区导致多院区失联

## 核心模块

| 模块 | 功能 |
|------|------|
| M1 场景卡引擎 | 状态机驱动的故障场景模拟 |
| M2 红队剧本引擎 | 漏洞检测与响应记录 |
| M3 漏洞分析引擎 | 缺口判定与 severity 评分 |
| M4 报告生成器 | HTML/JSON/评分卡输出 |
| M5 API+CLI 接入层 | FastAPI + Typer CLI |
| M6 审计链引擎 | HMAC 链式完整性校验 |

## 技术栈

- **Python FastAPI** - API 服务
- **Typer** - CLI 命令行工具
- **SQLite** - 本地数据存储
- **Pydantic** - 数据校验
- **Jinja2** - HTML 报告模板
- **HMAC-SHA256** - 审计链完整性

## 目录结构

```
hospital-cloud-adversarial-tester/
├── src/
│   ├── scenario/      # M1 场景卡引擎
│   ├── redteam/      # M2 红队剧本引擎
│   ├── vuln/         # M3 漏洞分析引擎
│   ├── report/       # M4 报告生成器
│   ├── audit/        # M6 审计链引擎
│   └── api/          # M5 API+CLI
├── data/
│   └── scenario_cards/  # 场景卡样例数据
├── tests/
├── templates/         # HTML 报告模板
└── README.md
```

## 部署方式

### Docker 本地部署（推荐）

```bash
docker build -t hospital-cloud-adversarial-tester .
docker run -p 8000:8000 \
  -e HMAC_SECRET=your-secret-key \
  hospital-cloud-adversarial-tester
```

### pip 安装

```bash
pip install -r requirements.txt
python -m src.api.main
```

## 配置

复制 `.env.example` 为 `.env` 并填写必要配置：

```bash
cp .env.example .env
```

主要配置项：
- `HMAC_SECRET` - 审计链完整性密钥
- `LOG_DIR` - 审计日志目录
- `DB_PATH` - SQLite 数据库路径

## 使用方式

### CLI 使用

```bash
# 列出所有场景卡
python -m src.api.cli scenario list

# 加载场景卡
python -m src.api.cli scenario load <scenario_id>

# 启动演练
python -m src.api.cli drill start --scenario <scenario_id>

# 提交响应步骤
python -m src.api.cli drill step --step-id <step_id> --response "..."

# 完成演练并生成报告
python -m src.api.cli drill complete

# 查看演练状态
python -m src.api.cli drill status

# 查询审计日志
python -m src.api.cli audit query --start-time "2024-01-01"
```

### API 使用

启动服务后访问 `http://localhost:8000/docs` 查看 OpenAPI 文档。

```bash
# 健康检查
curl http://localhost:8000/health

# 启动演练
curl -X POST http://localhost:8000/drill/start \
  -H "Content-Type: application/json" \
  -d '{"scenario_id": "account_suspended_001"}'

# 提交响应
curl -X POST http://localhost:8000/drill/step \
  -H "Content-Type: application/json" \
  -d '{"step_id": "step_001", "response": "已联系云厂商"}'

# 完成演练
curl -X POST http://localhost:8000/drill/complete

# 获取报告
curl http://localhost:8000/report/latest
```

## API 路由参考

| 路由 | 方法 | 说明 |
|------|------|------|
| `/health` | GET | 存活探活 |
| `/ready` | GET | 就绪检查 |
| `/metrics` | GET | 监控指标 |
| `/scenario` | GET | 列出场景卡 |
| `/scenario/{id}` | GET | 场景卡详情 |
| `/scenario/{id}/load` | POST | 加载场景卡 |
| `/drill/start` | POST | 启动演练 |
| `/drill/step` | POST | 提交响应 |
| `/drill/complete` | POST | 完成演练 |
| `/drill/status` | GET | 演练状态 |
| `/report` | GET | 历史报告 |
| `/report/{id}` | GET | 报告详情 |

## 开发

```bash
# 安装开发依赖
pip install -r requirements.txt

# 运行测试
pytest tests/ -v

# 代码检查
ruff check src/

# API 文档
# 访问 http://localhost:8000/docs
```

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |